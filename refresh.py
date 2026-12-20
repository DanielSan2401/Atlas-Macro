#!/usr/bin/env python3
"""ATLAS public-data collector. Runs locally or in GitHub Actions.
FRED official API requires a FREE user-owned key; BLS provides keyless fallback.
Never substitutes invented values for an unavailable source.
"""
from __future__ import annotations
import csv
from datetime import date, datetime, timedelta, timezone
import hashlib
import io
import json
import logging
import math
import os
from pathlib import Path
import re
import sys
import time

from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET
import requests
from fed_speak import update_fed
from macro_events import detect_events, merge_events, telegram_lines
from data_quality import validate, verify_payroll_bls
from free_sources import BLS_SERIES, BLS_URL, FRED_URL, fetch_bls_batch, parse_fred_api
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'data'
CONF = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))
log = logging.getLogger('atlas')
logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
TODAY = date.today()
SESSION = requests.Session()
SESSION.headers.update({'User-Agent': 'AtlasMacroTerminal/1.0 (public research data collector; github pages static dashboard)', 'Accept': 'text/csv,application/json,application/xml,application/rss+xml,*/*'})
SESSION.mount('https://', HTTPAdapter(max_retries=Retry(total=2, backoff_factor=.6, status_forcelist=[429, 500, 502, 503, 504])))


def fetch(url, params=None, timeout=28):
    r = SESSION.get(url, params=params, timeout=timeout)
    r.raise_for_status()
    if len(r.content) < 15:
        raise ValueError('Empty or invalid response')
    return r


def safe_read(path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':'), allow_nan=False), encoding='utf-8')


def clean_points(data):
    by_date = {}
    for d, v in data:
        try:
            d = str(d)[:10]
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', d): continue
            value = float(v)
            if math.isfinite(value): by_date[d] = round(value, 6)
        except (ValueError, TypeError):
            continue
    return [[k, by_date[k]] for k in sorted(by_date)]


def parse_fred_csv(text, key):
    rows = csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
    if not rows.fieldnames or key not in rows.fieldnames:
        raise ValueError(f'CSV missing {key}; headers={rows.fieldnames}')
    dcol = 'observation_date' if 'observation_date' in rows.fieldnames else 'DATE' if 'DATE' in rows.fieldnames else rows.fieldnames[0]
    return clean_points((row.get(dcol), row.get(key)) for row in rows)


def parse_stooq_csv(text):
    if 'No data' in text[:120] or 'Exceeded' in text[:120]:
        raise ValueError(text[:120])
    rows = csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
    if not rows.fieldnames or 'Date' not in rows.fieldnames or 'Close' not in rows.fieldnames:
        raise ValueError('Stooq did not return OHLC daily CSV')
    return clean_points((row['Date'], row['Close']) for row in rows)


def transform_points(raw, transform='raw', scale=1.0):
    """Keep transforms derived from raw history, not from previously transformed values."""
    vals = clean_points(raw)
    out = []
    for i, (d, v) in enumerate(vals):
        val = v * scale
        if transform == 'yoy':
            key = f'{int(d[:4])-1:04d}{d[4:7]}'
            past = next((pv for pd, pv in vals[max(0, i-20):i] if pd[:7] == key), None)
            if past is None or past == 0: continue
            val = (v / past - 1) * 100
        elif transform == 'diff':
            if i == 0: continue
            val = (v - vals[i-1][1]) * scale
        elif transform == 'qoq_annualized':
            if i == 0 or vals[i-1][1] == 0: continue
            val = ((v / vals[i-1][1]) ** 4 - 1) * 100
        out.append([d, round(val, 5)])
    return out[-3000:]


def update_series(meta, existing, bls=None):
    """Only official, attributable economic sources are ingested.

    Returns transformed data, error, raw readings, actual distributor. A
    fallback BLS record is NOT represented as a second verified FRED source.
    """
    source=meta['source'];key=meta['id']
    bls=bls or {}
    provider='FRED'
    try:
        if source.startswith('FRED:'):
            api_key=os.environ.get('FRED_API_KEY','').strip()
            if not api_key:
                if key not in bls:
                    raise ValueError('Free FRED_API_KEY not configured in GitHub Actions secrets')
                points=bls[key]
                provider='BLS_DIRECT'
            else:
                try:
                    response=fetch(FRED_URL,{
                        'series_id':key,'api_key':api_key,'file_type':'json',
                        'observation_start':'2011-01-01','observation_end':TODAY.isoformat()})
                    points=clean_points(parse_fred_api(response.json(),key))
                except (requests.RequestException,ValueError,KeyError):
                    if key not in bls:raise
                    points=bls[key]
                    provider='BLS_DIRECT'
                    log.warning('%s: FRED unavailable; using independently sourced BLS direct series %s',
                                key,BLS_SERIES[key])
        elif source.startswith('STOOQ:'):
            # Older configurations may still contain ETF proxies. Not used for
            # the macro-only profile; TradingView is the live-price workstation.
            provider='STOOQ_EOD'
            params={'s':key.lower(),'i':'d','d1':'20170101',
                    'd2':TODAY.strftime('%Y%m%d')}
            response=fetch('https://stooq.com/q/d/l/',params)
            points=parse_stooq_csv(response.text)
        else:raise ValueError('Unrecognised source')
        if not points:raise ValueError('No valid source observations')
        transformed=transform_points(points,meta['transform'],meta.get('scale',1))
        if not transformed:raise ValueError('No valid transformed observations')
        return transformed,None,points,provider
    except Exception as exc:
        message=f'{key}: {type(exc).__name__}: {str(exc)[:145]}'
        log.warning(message)
        return existing,message,None,provider

def classify_news(title):
    t = title.lower()
    high = ('fomc', 'interest rate decision', 'monetary policy decision', 'consumer price index', 'employment situation',
            'nonfarm payroll', 'central bank rate', 'federal funds rate', 'federal open market', 'gross domestic product',
            'core inflation', 'inflation report', 'financial stability', 'bank failure')
    medium = ('inflation', 'unemployment', 'jobs', 'job openings', 'growth', 'economic outlook', 'treasury', 'liquidity',
              'crude oil', 'oil stocks', 'trade policy', 'tariff', 'bond', 'balance sheet', 'gdp', 'consumer spending')
    if any(w in t for w in high): return 'HIGH'
    if any(w in t for w in medium): return 'WATCH'
    return 'INFO'


def parse_feed(feed, old):
    """Parse RSS 2.0 and Atom XML from authoritative feeds using stdlib only."""
    r = fetch(feed['url'], timeout=18)
    root = ET.fromstring(r.content)
    entries = root.findall('.//item')
    if not entries:
        entries = root.findall('.//{http://www.w3.org/2005/Atom}entry')
    if not entries: raise ValueError('Feed returned no RSS or Atom entries')
    items=[]
    ns='{http://www.w3.org/2005/Atom}'
    def gettext(entry, *names):
        for tag in names:
            val=entry.findtext(tag)
            if val and val.strip(): return val.strip()
        return ''
    for entry in entries[:35]:
        title=re.sub('<[^>]*>', '', gettext(entry,'title',ns+'title')).strip()
        link=gettext(entry, 'link')
        if not link:
            for el in entry.findall(ns+'link'):
                if el.attrib.get('rel') in ('', 'alternate', None) and el.attrib.get('href'):
                    link=el.attrib['href'].strip();break
        if not (title and link.startswith('http')):continue
        rawdate=gettext(entry, 'pubDate',ns+'published',ns+'updated','{http://purl.org/dc/elements/1.1/}date')
        dt=''
        if rawdate:
            try: dt=parsedate_to_datetime(rawdate).astimezone(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
            except (TypeError, ValueError, OverflowError):
                try: dt=datetime.fromisoformat(rawdate.replace('Z','+00:00')).astimezone(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
                except (TypeError, ValueError):pass
        uid=hashlib.sha256(link.encode()).hexdigest()[:18]
        items.append({'id':uid,'title':title[:240], 'url':link, 'date':dt, 'source':feed['tag'],
                      'level':classify_news(title), 'feed':feed['name']})
    return items


def update_news(previous):
    seen = {n['id']:n for n in previous if isinstance(n,dict) and 'id' in n}
    warnings=[]; successes=0
    for feed in CONF['feeds']:
        try:
            articles=parse_feed(feed, previous)
            for item in articles: seen[item['id']] = item
            successes+=1
        except Exception as e:
            warnings.append(f"Feed {feed['tag']}: {type(e).__name__}: {str(e)[:100]}")
    arr=list(seen.values())
    arr.sort(key=lambda x: (x.get('date') or '',x.get('id') or ''), reverse=True)
    return arr[:1800], warnings, successes

# CFTC legacy futures only: weekly non-commercial net as a share of contract open interest.
COT_PATTERNS={
    'ES': [r'^E-MINI S&P 500', r'S&P 500 STOCK INDEX'],
    'NQ': [r'^NASDAQ-100 STOCK INDEX \(MINI\)', r'^E-MINI NASDAQ-100', r'NASDAQ-100 STOCK INDEX'],
    'RTY': [r'^RUSSELL 2000', r'E-MINI RUSSELL 2000'],
    'YM': [r'^DJIA', r'^DOW JONES INDUSTRIAL'],
    'GC': [r'^GOLD - ', r'^GOLD$'],
    'SI': [r'^SILVER - ', r'^SILVER$'],
    'CL': [r'CRUDE OIL, LIGHT SWEET', r'^LIGHT SWEET CRUDE'],
    'DXY': [r'^U\.S\. DOLLAR INDEX', r'^USD INDEX'],
}

def update_cot(previous):
    try:
        cutoff=(TODAY-timedelta(days=105)).strftime('%Y-%m-%dT00:00:00')
        data=fetch('https://publicreporting.cftc.gov/resource/6dca-aqww.json',{
            '$select':'market_and_exchange_names,report_date_as_yyyy_mm_dd,noncomm_positions_long_all,noncomm_positions_short_all,open_interest_all',
            '$where':f"report_date_as_yyyy_mm_dd >= '{cutoff}'",
            '$order':'report_date_as_yyyy_mm_dd DESC', '$limit':12000}, timeout=35).json()
        if not isinstance(data,list) or len(data)<5: raise ValueError('No COT records received')
        out={}
        for asset, pats in COT_PATTERNS.items():
            matched=[]
            # Choose one stable contract market, not several lookalikes aggregated.
            match_name=None
            for pat in pats:
                candidates = sorted({r.get('market_and_exchange_names','') for r in data
                    if re.search(pat,r.get('market_and_exchange_names',''),re.I)
                    and 'MICRO' not in r.get('market_and_exchange_names','').upper()})
                if candidates:
                    match_name=candidates[0]; break
            if not match_name: continue
            for row in data:
                if row.get('market_and_exchange_names') != match_name: continue
                try:
                    oi=float(row['open_interest_all']); long=float(row['noncomm_positions_long_all']); short=float(row['noncomm_positions_short_all'])
                    if oi<=0: continue
                    matched.append({'date':row['report_date_as_yyyy_mm_dd'][:10], 'net':round(long-short), 'pct_oi':round((long-short)/oi*100,2), 'oi':round(oi)})
                except (KeyError, ValueError, TypeError):continue
            unique={r['date']:r for r in matched}
            if unique:
                out[asset]={'contract':match_name,'points':sorted(unique.values(),key=lambda r:r['date'])[-16:]}
        if not out: raise ValueError('No selected contracts matched; check CFTC name mappings')
        return out, None
    except Exception as e:
        msg=f'CFTC: {type(e).__name__}: {str(e)[:150]}'
        log.warning(msg)
        return previous, msg


def latest_delta(points):
    if not isinstance(points,list) or len(points)<2:return None
    return points[-1][1]-points[-2][1]


def max_age_days(frequency):
    return {'Daily':7, 'Weekly':20,'Monthly':75,'Quarterly':155}.get(frequency,30)


def alerts_for(series, quality=None):
    result=[]
    for m in CONF['series']:
        if quality is not None and quality.get(m['id'],{}).get('state')!='ok': continue
        ps=series.get(m['id'], [])
        if len(ps)<2: continue
        try:
            age=(TODAY-date.fromisoformat(ps[-1][0])).days
        except ValueError:continue
        if age<0 or age>max_age_days(m['frequency']):continue
        delta=latest_delta(ps)
        thr=m['threshold']
        if delta is None or abs(delta)<thr: continue
        severity='HIGH' if abs(delta)>=2*thr else 'WATCH'
        result.append({'id':m['id']+'_'+ps[-1][0], 'series_id':m['id'], 'date':ps[-1][0], 'delta':round(delta,5),
                       'level':severity,'direction':'up' if delta>0 else 'down', 'threshold':thr,
                       'name':m['name'],'category':m['category'], 'impact':m['impact'], 'unit':m['unit']})
    result.sort(key=lambda a: (0 if a['level']=='HIGH' else 1, -next(m['priority']==1 for m in CONF['series'] if m['id']==a['series_id']),a['series_id']))
    return result


def create_snapshots(series, old):
    snapshot={'captured_at':datetime.now(timezone.utc).isoformat(timespec='seconds'),
              'values':{m['id']:{'date':series[m['id']][-1][0], 'value':series[m['id']][-1][1]}
                        for m in CONF['series'] if series.get(m['id'])}}
    if not snapshot['values']:return old
    # One snapshot per refresh, updates every run; preserves data vintages from this point onward.
    return (old+[snapshot])[-4500:]


def telegram_notify(alerts, events):
    """Optional event-triggered Telegram notifications. No bot setup = no send.

    Sent IDs stored in the repository data archive to prevent repeated messages.
    Never claim a surprise relative to consensus (we do not license consensus).
    """
    token=os.environ.get('TELEGRAM_BOT_TOKEN','').strip()
    chat=os.environ.get('TELEGRAM_CHAT_ID','').strip()
    if not (token and chat):return
    prior=set(safe_read(OUT/'sent_notifications.json',[]))
    recent=[]
    for event in events:
        event_id='macro:'+event['id']
        if event_id in prior:continue
        try:
            hours=(datetime.now(timezone.utc)-datetime.fromisoformat(event['detected_at'])).total_seconds()/3600
        except (ValueError,TypeError,KeyError):continue
        if 0<=hours<=36:recent.append(event)
    new_alerts=[a for a in alerts if a['level']=='HIGH' and
                a['id']+'_'+a['level'] not in prior]
    if not (recent or new_alerts):return
    lines=['ATLAS · New macro updates / research signals','New periods are NOT consensus surprises.']
    lines.extend(telegram_lines(recent[:6]))
    for a in new_alerts[:3]:
        lines.append(f"• Significant move: {a['name']}: {a['delta']:+.2f} {a['unit']} vs prior ({a['date']})")
    if len(recent)>6 or len(new_alerts)>3:
        lines.append('Other updates available in the ATLAS Macro Desk.')
    lines.append('https://danielsan2401.github.io/Atlas-Macro/')
    try:
        body='\n'.join(lines)
        r=SESSION.post(f'https://api.telegram.org/bot{token}/sendMessage',
                       json={'chat_id':chat,'text':body[:3950]},timeout=12)
        r.raise_for_status()
        ids={'macro:'+e['id'] for e in recent[:6]}
        ids|={a['id']+'_'+a['level'] for a in new_alerts[:3]}
        save_json(OUT/'sent_notifications.json',sorted(prior|ids)[-3000:])
    except Exception as e:
        log.warning('Telegram send failed: %s',str(e)[:140])

def main():
    OUT.mkdir(exist_ok=True)
    previous=safe_read(OUT/'history.json', {'series':{},'news':[],'cot':{},'snapshots':[],'fed_speak':{}})
    existing=previous.get('series',{})
    series={};quality={};warnings=[];success=0
    bls={}
    try:
        bls=fetch_bls_batch(SESSION,TODAY)
        log.info('Official BLS fallback: %d valid monthly series',len(bls))
    except Exception as exc:
        warnings.append(f"BLS primary API fallback: {type(exc).__name__}: {str(exc)[:110]}")
    for i,m in enumerate(CONF['series'],1):
        result,error,raw,provider=update_series(m,existing.get(m['id'],[]),bls)
        q=validate(m,result,source_error=error,raw=raw,today=TODAY)
        if provider=='BLS_DIRECT':
            q['source']='BLS:'+BLS_SERIES[m['id']]
            q['source_url']='https://download.bls.gov/pub/time.series/'
            q['cross_check']='single_source_bls'
            q['cross_check_note']='Direct official BLS data; not independently confirmed by FRED.'
            q['note']='BLS official fallback for '+m['id']+'; reference-period date, not publication date. '+q['note']
        if provider=='FRED' and m['id']=='PAYEMS' and not error and q['state']!='invalid' and raw:
            check,note=verify_payroll_bls(fetch,raw)
            q['cross_check']=check
            q['cross_check_note']=note
            if check=='mismatch':
                q['state']='invalid'
                q['note']='Quarantined: '+note
        quality[m['id']]=q
        if error: warnings.append(error)
        if q['state'] in ('invalid','stale','derived_gap'):
            warnings.append(f"{m['id']} QA {q['state']}: {q['note']}")
        # Never show a value that failed identity, unit, arithmetic or primary-source
        # cross-check. Previously collected source-error values remain in history,
        # clearly labelled unavailable/last-known until successfully refreshed.
        series[m['id']]=[] if q['state']=='invalid' else result
        if not error and q['state']!='invalid':success+=1
        log.info('%02d/%02d %s %s',i,len(CONF['series']),m['id'],
                 f"{len(series[m['id']])} observations | QA {q['state']} | {q['cross_check']}")

    news,news_warn,news_count=update_news(previous.get('news',[]));warnings.extend(news_warn)
    cot,cot_error=update_cot(previous.get('cot',{}))
    fed_speak,fed_warnings=update_fed(fetch,previous.get('fed_speak',{}),ROOT,TODAY)
    warnings.extend(fed_warnings)
    if cot_error:warnings.append(cot_error)
    snapshots=create_snapshots(series,previous.get('snapshots',[]))
    alerts=alerts_for(series,quality)
    new_events=detect_events(CONF['series'],previous,series,quality,fed_speak)
    events=merge_events(previous.get('events',[]),new_events)
    if not any(series.values()) and not news and not cot:
        raise SystemExit('No data was available. Existing files unchanged; check source connectivity.')
    state={'generated_at':datetime.now(timezone.utc).isoformat(timespec='seconds'),
           'status':'live' if success==len(CONF['series']) and not warnings else 'partial' if success else 'stale',
           'data':{'series':series,'news':news,'cot':cot,'snapshots':snapshots,'fed_speak':fed_speak,'quality':quality,'events':events},
           'diagnostics':{'series_success':success,'series_total':len(CONF['series']),'news_feeds_success':news_count,
                          'news_feeds_total':len(CONF['feeds']),'fed_speeches':len(fed_speak['speeches']),
                          'telegram_ready':bool(os.environ.get('TELEGRAM_BOT_TOKEN','').strip() and os.environ.get('TELEGRAM_CHAT_ID','').strip()),
                          'fred_api_key_configured':bool(os.environ.get('FRED_API_KEY','').strip()),
                          'source_profile':'official_macro_only',
                          'bls_direct_series':sum(q['source'].startswith('BLS:') for q in quality.values()),
                          'stored_macro_events':len(events),
                          'quality_counts':{k:sum(q['state']==k for q in quality.values()) for k in ('ok','stale','derived_gap','source_error','invalid')},'warnings':warnings}}
    save_json(OUT/'history.json',state['data'])
    save_json(OUT/'status.json',{'generated_at':state['generated_at'],'status':state['status'],'diagnostics':state['diagnostics']})
    save_json(OUT/'alerts.json',alerts)
    # Javascript embedding makes the downloadable .html work from a local file (no CORS).
    payload={'generated_at':state['generated_at'],'status':state['status'],'config':CONF,
             **state['data'],'alerts':alerts,'diagnostics':state['diagnostics']}
    (OUT/'embedded.js').write_text('window.ATLAS_DATA = '+json.dumps(payload,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
    telegram_notify(alerts,events)
    log.info('Complete. %d/%d series, %d feeds, %d alerts, %d new macro events, %d COT assets',success,len(CONF['series']),news_count,len(alerts),len(new_events),len(cot))
    # Exit successfully if at least one fresh data provider succeeded; missing individual sources are marked.
    if not success and not news_count and cot_error:
        raise SystemExit('All providers failed; retained last-good results')

if __name__=='__main__':main()
