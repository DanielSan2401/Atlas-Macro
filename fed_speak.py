"""Cautious Federal Reserve speech tracker.

Uses official Board-of-Governors speech URLs. Explicit policy stances are curated
from cited primary sources. Newly collected speeches are archived automatically,
but a stance only changes on tightly matched first-person rate-language; these
new classifications are labelled provisional, not a FOMC vote prediction.
"""
import json
import re
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urljoin
from bs4 import BeautifulSoup

BASE = 'https://www.federalreserve.gov'
INDEX = f'{BASE}/newsevents/speech/'
FEDWATCH = 'https://www.cmegroup.com/markets/interest-rates/cme-fedwatch-tool'
CALENDAR = 'https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm'
# Source: Fed's revised tentative 2027 calendar, November 12, 2026.
MEETINGS = [
  ('2026-12-08','2026-12-09','rate'),
  ('2027-01-26','2027-01-27','rate'),('2027-03-16','2027-03-17','rate'),
  ('2027-04-27','2027-04-28','rate'),('2027-06-08','2027-06-09','rate'),
  ('2027-07-27','2027-07-28','rate'),('2027-09-14','2027-09-15','rate'),
  ('2027-10-26','2027-10-27','strategy-only'),('2027-11-16','2027-11-17','rate'),
  ('2028-01-25','2028-01-26','rate'),
]
KNOWN = {'waller':('Christopher Waller','Federal Reserve Governor'),
         'cook':('Lisa Cook','Federal Reserve Governor'),
         'bowman':('Michelle Bowman','Vice Chair for Supervision'),
         'jefferson':('Philip Jefferson','Federal Reserve Vice Chair'),
         'warsh':('Kevin Warsh','Federal Reserve Chair'),
         'barr':('Michael Barr','Federal Reserve Governor'),
         'powell':('Jerome Powell','Federal Reserve Governor'),
         'miran':('Stephen Miran','Federal Reserve Governor'),
         'williams':('John Williams','New York Fed President')}
NY_SPEECH_URL = re.compile(r'/newsevents/speeches/(20\d\d)/wil(\d{6})(?:[a-z])?$',re.I)
SPEECH_URL = re.compile(r'/newsevents/speech/([a-z]+)(20\d{6})[a-z]\.htm$',re.I)

def meeting(today):
    previous=[(start,end) for start,end,kind in MEETINGS if kind=='rate' and end<today.isoformat()]
    prior_end=previous[-1][1] if previous else None
    for start,end,kind in MEETINGS:
        if end>=today.isoformat() and kind=='rate':
            return {'start':start,'end':end,'previous_end':prior_end,
                    'kind':'rate-setting','source':CALENDAR,
                    'note':'Meeting dates tentative; prior-meeting stances are historical.'}
    return {'start':None,'end':None,'previous_end':prior_end,'kind':'unverified',
            'source':CALENDAR,'note':'Check official FOMC calendar for future meetings.'}

def extract_board_links(html, today, days=130):
    """Parse speech links, without relying on a fragile page-layout selector."""
    soup = BeautifulSoup(html,'html.parser')
    results={}
    for a in soup.find_all('a', href=True):
        url=urljoin(BASE,a['href']).split('?')[0]
        m=SPEECH_URL.search(url)
        if not m:continue
        surname, eight=m.groups()
        if surname not in KNOWN:continue
        try: issued=date(int(eight[:4]),int(eight[4:6]),int(eight[6:8]))
        except ValueError:continue
        if issued>today or (today-issued).days>days:continue
        results[url]={'id':url, 'speaker_id':surname, 'speaker':KNOWN[surname][0],
                      'date':issued.isoformat(),'title':a.get_text(' ',strip=True) or 'Fed speech',
                      'url':url, 'source':'Federal Reserve Board'}
    return sorted(results.values(),key=lambda x:x['date'],reverse=True)


def extract_ny_links(html, today, days=130):
    soup=BeautifulSoup(html,'html.parser')
    found={}
    for a in soup.find_all('a',href=True):
        url=urljoin('https://www.newyorkfed.org/',a['href']).split('?')[0].rstrip('/')
        m=NY_SPEECH_URL.search(url)
        if not m:continue
        yyyy,short=m.groups()
        try:issued=date(2000+int(short[:2]),int(short[2:4]),int(short[4:6]))
        except ValueError:continue
        if str(issued.year)!=yyyy or issued>today or (today-issued).days>days:continue
        found[url]={'id':url,'speaker_id':'williams','speaker':'John Williams',
                    'date':issued.isoformat(),'title':a.get_text(' ',strip=True) or 'NY Fed speech',
                    'url':url,'source':'New York Fed'}
    return sorted(found.values(),key=lambda x:x['date'],reverse=True)


def extract_speech_text(html):
    soup=BeautifulSoup(html,'html.parser')
    for tag in soup(['script','style','nav','footer','aside']):tag.decompose()
    body=soup.select_one('#article') or soup.select_one('main') or soup.select_one('.col-xs-12') or soup
    text=body.get_text(' ',strip=True)
    return re.sub(r'\s+',' ',text)[:65000]

# Very conservative: only first-person expressions with an explicit change/hold.
# Never turn references to 2025 votes or hypotheticals into a firm next-meeting preference.
RATE_MOVE_PATTERNS = [
    ('Hawkish', 'Rate increase favoured (size unverified)', r'\bI (?:am |would be |will be |remain )?(?:leaning toward |inclined to |prepared to )?(?:support(?:ing)?|favor(?:ing)?|prefer(?:ring)?) (?:an? )?(?:increase|hike|raising|raise)\b'),
    ('Dovish', 'Rate cut signalled', r'\bI (?:am |would be |will be |remain )?(?:leaning toward |inclined to |prepared to )?(?:support(?:ing)?|favor(?:ing)?|prefer(?:ring)?) (?:an? )?(?:cut|decrease|reduction|lowering)\b'),
    ('Hold / pause', 'Hold signalled', r'\bI (?:am |would be |will be )?(?:leaning toward |inclined to )?(?:support(?:ing)?|favor(?:ing)?|prefer(?:ring)?) (?:holding|keeping|maintaining) (?:the |our )?(?:policy |interest )?rates?\b')
]

def provisional_policy(text, meeting_end):
    # Scope to a sentence/phrase, and accept only first-person policy guidance.
    sentences=re.split(r'(?<=[.!?])\s+(?=[A-Z“I])',text)
    for sentence in sentences:
        if len(sentence)>650 or not re.search(r'(?:policy rate|federal funds|interest rate|rate hike|rate cut|basis point|rates? at the|FOMC)',sentence,re.I):continue
        for stance,outcome,pattern in RATE_MOVE_PATTERNS:
            if re.search(pattern,sentence,re.I):
                if re.search(r'\b(?:not|never|unlikely|hypothetical|last year|previously|in 2025|at the prior meeting)\b',sentence,re.I):continue
                evidence=re.sub(r'\s+',' ',sentence).strip()[:290]
                return {'stance':stance,'outcome':outcome,'confidence':'Provisional automated match',
                        'evidence':evidence,'explanation':'Automatic keyword match; inspect the full speech and meeting context before trusting this interpretation.'}
    return None


def update_fed(fetch, previous, root, today=None):
    today=today or date.today()
    seed=json.loads((Path(root)/'fed_seed.json').read_text(encoding='utf-8'))
    past_speakers={x['id']:x for x in previous.get('speakers',[]) if x.get('id')}
    speakers={x['id']:dict(past_speakers.get(x['id'],x)) for x in seed['speakers']}
    # Don't overwrite an explicit newer policy stance with an old, fixed reference.
    for x in seed['speakers']:
        prev=speakers[x['id']]
        if prev.get('policy_date','') < x['policy_date']:speakers[x['id']]=dict(x)
    seen={x['id']:x for x in previous.get('speeches',[]) if x.get('id')}
    warnings=[];links=[]
    year=today.year
    for y in [year,year-1]:
        try:
            r=fetch(f'{INDEX}{y}-speeches.htm',timeout=20)
            links.extend(extract_board_links(r.text,today))
        except Exception as exc:warnings.append(f'Fed Board {y} speech index: {type(exc).__name__}: {str(exc)[:95]}')
    try:
        ny=fetch('https://www.newyorkfed.org/newsevents/speeches/index',timeout=20)
        links.extend(extract_ny_links(ny.text,today))
    except Exception as exc:warnings.append(f'New York Fed speech index: {type(exc).__name__}: {str(exc)[:95]}')
    new=[x for x in links if x['id'] not in seen]
    # Limit requests and preserve incremental history; backlog will be filled on the next run.
    for item in new[:12]:
        speaker=speakers.get(item['speaker_id'])
        try:
            body=extract_speech_text(fetch(item['url'],timeout=18).text)
            signal=provisional_policy(body,meeting(today).get('end'))
            item['signal']=signal
            seen[item['id']]=item
            if speaker:
                if item['date']>speaker.get('latest_date',''):
                    speaker.update({'latest_date':item['date'],'latest_title':item['title'],'latest_url':item['url']})
                if signal and item['date']>speaker.get('policy_date',''):
                    speaker.update(signal)
                    speaker.update({'policy_date':item['date'],'policy_title':item['title'],'policy_url':item['url']})
        except Exception as exc:
            warnings.append(f'Fed speech {item["date"]}/{item["speaker_id"]}: {type(exc).__name__}: {str(exc)[:80]}')
    for x in links:
        speaker=speakers.get(x['speaker_id'])
        if speaker and x['date']>speaker.get('latest_date',''):
            speaker.update({'latest_date':x['date'],'latest_title':x['title'],'latest_url':x['url']})
        if x['id'] not in seen:
            # Headline may be indexed while full transcript fetch is pending.
            seen[x['id']]={**x,'signal':None}
    full=sorted(seen.values(),key=lambda x:x.get('date',''),reverse=True)[:550]
    # Do not promote lower-confidence latest remarks to a firm or forecast outcome.
    return {'as_of':today.isoformat(),'meeting':meeting(today),
            'market_probability_url':FEDWATCH,'market_probability':None,
            'coverage':'Fed Board speeches and New York Fed President speeches only; other 11 regional Reserve Bank presidents and unscripted Q&A are not yet integrated.',
            'speakers':sorted(speakers.values(),key=lambda s:(s['stance'] not in ('Hawkish','Dovish'),s['name'])),
            'speeches':full},warnings
