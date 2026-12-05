"""Generate clearly synthetic preview data for offline UI exploration.
Never run this on an activated live dashboard.
"""
import calendar, json, math, random
from fed_speak import meeting
from datetime import date, timedelta
from pathlib import Path
random.seed(619)
P=Path(__file__).resolve().parent
cfg=json.loads((P/'config.json').read_text())
END=date(2026,11,6)
bases={'DGS2':3.85,'DGS5':4.03,'DGS10':4.31,'DGS30':4.67,'DFII10':1.91,'T10Y2Y':.46,'SOFR':3.78,'EFFR':3.75,
 'T10YIE':2.35,'T5YIE':2.48,'T5YIFR':2.43,'CPIAUCSL':2.85,'CPILFESL':2.95,'PCEPI':2.60,'PCEPILFE':2.80,'PPIACO':2.1,
 'PAYEMS':135,'UNRATE':4.35,'ICSA':225,'JTSJOL':7.4,'INDPRO':.8,'RSAFS':3.2,'GDPC1':2.15,'UMCSENT':67,
 'VIXCLS':21.0,'BAMLH0A0HYM2':3.45,'BAMLC0A0CM':.98,'NFCI':-.33,'STLFSI4':-.38,
 'WALCL':6850,'WRESBAL':3100,'RRPONTSYD':280,'WTREGEN':780,'M2SL':3.6,
 'DTWEXBGS':124.9,'DEXJPUS':151.3,'DEXUSEU':1.07,'DCOILWTICO':75.3,'DCOILBRENTEU':79.5,'DHHNGSP':3.1,'PCOPPUSDM':9500,
 'SP500':6140,'NASDAQCOM':20210,'DJIA':46520,'QQQ.US':517,'IWM.US':233,'GLD.US':294,'SLV.US':31,'UUP.US':27.4,
 'USO.US':72,'TLT.US':92.4,'HYG.US':80.4}
vol={'DGS2':.04,'DGS10':.04,'DGS30':.04,'DFII10':.03,'T10YIE':.03,'T5YIE':.03,'T5YIFR':.02,'VIXCLS':.5,'UNRATE':.08,'CPIAUCSL':.09,'CPILFESL':.09,'PCEPILFE':.07,'PAYEMS':28,'WALCL':36,'WRESBAL':50,'WTREGEN':35,'RRPONTSYD':25,'DCOILWTICO':1.6,'GLD.US':2.4,'SLV.US':.5,'SP500':30,'NASDAQCOM':110,'DJIA':150,'PCOPPUSDM':100,'GDPC1':.25}
shocks={'DGS10':.17,'DFII10':.12,'T10YIE':.14,'VIXCLS':4.7,'CPIAUCSL':.31,'UNRATE':.22,'DCOILWTICO':4.8,'GLD.US':-5.6,'WALCL':-103,'DEXJPUS':-2.8}
series={}
for m in cfg['series']:
    base=bases.get(m['id'],100)
    freq=m['frequency']
    if freq=='Daily':
        dates=[END-timedelta(days=i) for i in range(435)]
        dates=sorted(d for d in dates if d.weekday()<5)
    elif freq=='Weekly':dates=sorted(END-timedelta(days=(END.weekday()-2)%7+i*7) for i in range(100))
    elif freq=='Monthly':
        dates=[]
        for i in range(0,60):
            y=2026-(11-1+i)//12;mo=(11-1-i)%12+1
            dates.append(date(y,mo,1))
        dates.sort()
    else:
        dates=[]
        for i in range(30):
            y=2026-(2+i)//4;mo=3*((2-i)%4)+1
            dates.append(date(y,mo,1))
        dates.sort()
    vv=base
    sigma=vol.get(m['id'],max(.005,abs(base)*.004))
    history=[]
    for i,d in enumerate(dates):
        vv+=random.gauss(0,sigma)
        vv+=(base-vv)*.018
        if i==len(dates)-1 and m['id'] in shocks:vv+=shocks[m['id']]
        if m['unit'] in ['%','% YoY','% ann.'] and 'rates' not in m['name'].lower() and vv < -2.5:vv=-2.5
        if m['unit']=='index' and 'VIX' in m['name']:vv=max(11,vv)
        history.append([str(d),round(vv,5)])
    series[m['id']]=history
alerts=[]
for m in cfg['series']:
    k=m['id'];p=series[k]
    if k in shocks:
        d=p[-1][1]-p[-2][1]
        alerts.append({'id':k+'_'+p[-1][0],'series_id':k,'date':p[-1][0],'delta':round(d,4),'level':'HIGH' if abs(d)>=2*m['threshold'] else 'WATCH','direction':'up' if d>0 else 'down','threshold':m['threshold'],'name':m['name'],'category':m['category'],'impact':m['impact'],'unit':m['unit']})
example={'generated_at':None,'status':'demo','config':cfg,'series':series,'news':[],'cot':{},'alerts':alerts,
         'snapshots':[],'fed_speak':{'as_of':'2026-12-05','meeting':meeting(date(2026,12,5)),'market_probability_url':'https://www.cmegroup.com/markets/interest-rates/cme-fedwatch-tool','market_probability':None,'coverage':'Dated primary-source speaker references; automatic updates only after activation. Federal Reserve Board coverage, not all regional Reserve Bank presidents.','speakers':json.loads((P/'fed_seed.json').read_text())['speakers'],'speeches':[]},'diagnostics':{'series_success':0,'series_total':len(cfg['series']),'news_feeds_success':0,'news_feeds_total':len(cfg['feeds']),'warnings':['DEMONSTRATION ONLY: synthetic history; run refresh.py to fetch genuine public data.']}}
(P/'data'/'embedded.js').write_text('window.ATLAS_DATA = '+json.dumps(example,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
print('Created synthetic preview for',len(series),'series,',sum(map(len,series.values())),'observations')
