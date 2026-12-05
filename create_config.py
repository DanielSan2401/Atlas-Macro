import json
from pathlib import Path

D=[]
def add(id,name,category,unit,frequency,description,why,impact,threshold,transform='raw',scale=1,decimals=2,priority=2,source=None):
    D.append(dict(id=id,name=name,category=category,source=source,source_url=(f'https://fred.stlouisfed.org/series/{source.split(":")[-1]}' if source.startswith('FRED:') else 'https://stooq.com/'),unit=unit,frequency=frequency,description=description,why=why,impact=impact,threshold=threshold,transform=transform,scale=scale,decimals=decimals,priority=priority))
F=lambda id,*a,**k: add(id,*a,source=f'FRED:{id}',**k)
S=lambda id,*a,**k: add(id,*a,source=f'STOOQ:{id}',**k)
# Bonds & expectations
F('DGS2','US 2Y Treasury yield','Rates','%','Daily','Constant-maturity two-year Treasury yield.','Sensitive to the expected Federal Reserve policy path.','rates',.08,priority=1)
F('DGS5','US 5Y Treasury yield','Rates','%','Daily','Constant-maturity five-year Treasury yield.','Tracks medium-term rates and policy repricing.','rates',.08)
F('DGS10','US 10Y Treasury yield','Rates','%','Daily','Constant-maturity ten-year Treasury yield.','A key discount rate for equities, duration and the US dollar.','rates',.08,priority=1)
F('DGS30','US 30Y Treasury yield','Rates','%','Daily','Constant-maturity thirty-year Treasury yield.','Long-duration financing, term premium and fiscal expectations.','rates',.10)
F('DFII10','US 10Y real yield','Rates','%','Daily','Market yield on 10-year Treasury Inflation-Protected Securities (TIPS).','Rising real yields can weigh heavily on gold and long-duration technology shares.','real_rates',.08,priority=1)
F('T10Y2Y','10Y–2Y yield curve','Rates','pp','Daily','10-year Treasury yield less two-year Treasury yield.','An inverted curve can signal restrictive monetary conditions; steepening can happen for different reasons.','curve',.10,priority=1)
F('SOFR','SOFR overnight funding','Rates','%','Daily','Secured overnight financing rate on Treasury repo transactions.','A funding-market barometer; unusually sharp spikes may signal money-market strain.','rates',.10)
F('EFFR','Effective Fed funds rate','Rates','%','Daily','Volume-weighted overnight federal funds transaction rate.','Shows the implemented US policy rate, distinct from market-implied future cuts.','rates',.10)
F('T10YIE','10Y breakeven inflation','Inflation','%','Daily','Nominal 10-year Treasury yield less 10-year TIPS real yield.','Market-implied inflation compensation, including inflation risk and liquidity premia; not a pure forecast.','breakeven',.10,priority=1)
F('T5YIE','5Y breakeven inflation','Inflation','%','Daily','Five-year Treasury inflation compensation from TIPS and nominal yields.','Medium-horizon pricing of inflation compensation.','breakeven',.10)
F('T5YIFR','5Y5Y forward inflation','Inflation','%','Daily','Five-year forward inflation compensation five years ahead.','Long-run market inflation compensation; watch sustained repricing.','breakeven',.08,priority=1)
F('CPIAUCSL','US headline CPI YoY','Inflation','% YoY','Monthly','Annual percentage change in the seasonally adjusted CPI-U index.','Consumer inflation shifts Fed-policy expectations; the initial release surprise matters more than the raw level.','inflation',.20,'yoy',priority=1)
F('CPILFESL','US core CPI YoY','Inflation','% YoY','Monthly','Annual percentage change in CPI excluding food and energy.','A persistence gauge for underlying inflation and rate expectations.','inflation',.20,'yoy',priority=1)
F('PCEPI','US headline PCE YoY','Inflation','% YoY','Monthly','Annual percentage change in the personal consumption expenditures price index.','The Fed targets 2% PCE inflation in the longer run.','inflation',.20,'yoy')
F('PCEPILFE','US core PCE YoY','Inflation','% YoY','Monthly','Annual percentage change in PCE prices excluding food and energy.','Closely watched measure of underlying price pressures.','inflation',.15,'yoy',priority=1)
F('PPIACO','US commodities PPI YoY','Inflation','% YoY','Monthly','Annual change in the all-commodities Producer Price Index (not final-demand PPI).','A broad input-price pressure indicator, not the headline PPI release.','inflation',1.00,'yoy')
# Growth and employment
F('PAYEMS','US nonfarm payroll change','Growth','k jobs','Monthly','Month-on-month change in total US nonfarm payroll jobs (thousands).','Labour momentum can reprice growth and monetary policy expectations.','growth',100,'diff',priority=1,decimals=0)
F('UNRATE','US unemployment rate','Growth','%','Monthly','Civilian unemployment rate, seasonally adjusted.','A rapid rise can signal weakening labour demand.','unemployment',.20,priority=1)
F('ICSA','US initial jobless claims','Growth','k claims','Weekly','Weekly seasonally adjusted first-time claims for unemployment insurance (reported in thousands).','A timely signal of labour-market deterioration when sustained.','unemployment',25,priority=1,decimals=0)
F('JTSJOL','US job openings','Growth','m jobs','Monthly','Number of job openings from the JOLTS survey, in millions.','Labour-demand slack helps frame future wage and inflation pressure.','growth',.30,scale=.001)
F('INDPRO','US industrial production YoY','Growth','% YoY','Monthly','Year-over-year change in the US Industrial Production Index.','Tracks manufacturing, mining and utilities output.','growth',1.0,'yoy')
F('RSAFS','US retail sales YoY','Growth','% YoY','Monthly','Year-over-year change in the advance retail and food-services sales estimate.','Consumer spending momentum and recession risk.','growth',1.0,'yoy')
F('GDPC1','US real GDP QoQ SAAR','Growth','% ann.','Quarterly','Quarter-over-quarter annualised change in real GDP levels; a calculated approximation.','Broadest US output gauge, though backward-looking and subject to revision.','growth',1.0,'qoq_annualized',priority=1)
F('UMCSENT','Michigan consumer sentiment','Growth','index','Monthly','University of Michigan consumer sentiment index, subject to distribution availability.','Signals household confidence; changes can shape consumption and risk mood.','growth',5.0,decimals=1)
# Credit, volatility, conditions
F('VIXCLS','VIX volatility index','Risk','index','Daily','Cboe VIX daily closing level, via FRED.','An options-implied gauge of expected S&P 500 volatility, not a directional predictor.','risk',2.0,priority=1)
F('BAMLH0A0HYM2','US high-yield OAS','Risk','pp','Daily','ICE BofA US High Yield Index option-adjusted credit spread.','Widening spreads often signal tighter risk appetite and credit stress.','credit',.20,priority=1)
F('BAMLC0A0CM','US investment-grade OAS','Risk','pp','Daily','ICE BofA US Corporate Index option-adjusted spread.','A broad premium for US investment-grade credit risk.','credit',.12)
F('NFCI','Chicago Fed financial conditions','Risk','index','Weekly','National Financial Conditions Index; higher readings imply tighter conditions.','Combines money markets, credit and leverage into a broad stress reading.','credit',.10)
F('STLFSI4','St Louis Fed financial stress','Risk','index','Weekly','Federal Reserve Bank of St. Louis Financial Stress Index, version 4.','A composite market stress measure; persistent rises are more informative than a single print.','credit',.20)
# Liquidity
F('WALCL','Fed total assets','Liquidity','$bn','Weekly','Assets on the Federal Reserve balance sheet, rescaled from millions to billions of dollars.','Balance sheet liquidity is only one part of the broader liquidity picture.','liquidity',50,scale=.001,decimals=0,priority=1)
F('WRESBAL','US reserve balances','Liquidity','$bn','Weekly','Reserve balances of US depository institutions, converted to USD billions.','A proxy for banking system reserve liquidity.','liquidity',75,scale=.001,decimals=0)
F('RRPONTSYD','Fed overnight reverse repo','Liquidity','$bn','Daily','Overnight reverse repurchase agreements, in billions of US dollars.','Declining reverse-repo balances can release cash elsewhere; context matters.','liquidity_inverse',50,decimals=0)
F('WTREGEN','Treasury General Account','Liquidity','$bn','Weekly','US Treasury General Account balance, converted from millions to billions.','TGA drawdowns can be liquidity supportive, all else equal; rebuilds can drain liquidity.','liquidity_inverse',75,scale=.001,decimals=0)
F('M2SL','US M2 money supply YoY','Liquidity','% YoY','Monthly','Year-over-year growth in M2 money supply.','Broad monetary expansion or contraction, with variable transmission lags.','liquidity',1.0,'yoy')
# FX
F('DTWEXBGS','Broad US dollar index','FX','index','Daily','Fed trade-weighted nominal broad US dollar index. Not the ICE DXY index.','US dollar strength often influences commodities and international financial conditions.','dollar',.75,priority=1)
F('DEXJPUS','USD/JPY','FX','JPY/$','Daily','Japanese yen per one US dollar.','Watch yen strength and funding-trade unwinds as potential risk events.','dollar',1.5)
F('DEXUSEU','EUR/USD','FX','$/EUR','Daily','US dollars per euro; a rise means a weaker dollar against the euro.','A liquid expression of relative US-versus-euro area rate expectations.','dollar_inverse',.015,decimals=4)
# Commodities
F('DCOILWTICO','WTI crude spot','Commodities','$/bbl','Daily','Cushing, OK WTI crude oil spot price from EIA, distributed by FRED.','Oil shocks affect CL directly and feed into inflation and growth expectations.','oil',3,priority=1)
F('DCOILBRENTEU','Brent crude spot','Commodities','$/bbl','Daily','Brent crude spot price (Europe) from EIA, distributed by FRED.','Global oil supply / demand and geopolitical risk barometer.','oil',3)
F('DHHNGSP','Henry Hub natural gas','Commodities','$/MMBtu','Daily','Henry Hub natural gas spot price from EIA.','Gas affects power, industrial costs and some inflation expectations.','oil',.4)
F('PCOPPUSDM','Copper global price','Commodities','$/tonne','Monthly','Monthly IMF global price of copper, in US dollars per metric tonne.','Industrial-demand and global growth sensitivity.','growth',400,decimals=0)
# Indices and proxies (ETF = proxy)
F('SP500','S&P 500 index','Markets','index','Daily','S&P 500 cash index daily close; not ES futures or real-time.','US large-cap risk benchmark and ES reference.','market',120,priority=1,decimals=1)
F('NASDAQCOM','Nasdaq Composite','Markets','index','Daily','Nasdaq Composite cash index; not Nasdaq-100 or NQ futures.','Growth/technology risk gauge, but composition differs from the NQ contract.','market',250,priority=1,decimals=1)
F('DJIA','Dow Jones Industrial Average','Markets','index','Daily','Dow Jones Industrial Average cash index; not YM futures.','Blue-chip US equity market benchmark.','market',450,decimals=0)
S('QQQ.US','NQ proxy · QQQ ETF','Markets','$','Daily','Invesco QQQ ETF daily close, a proxy for Nasdaq-100; not NQ futures.','Follows large-cap Nasdaq-100 exposure with ETF tracking and trading-session differences.','market',9,priority=1)
S('IWM.US','RTY proxy · IWM ETF','Markets','$','Daily','iShares Russell 2000 ETF daily close; not RTY futures.','Small-cap equity risk, often sensitive to funding costs and domestic growth.','market',5,priority=1)
S('GLD.US','Gold proxy · GLD ETF','Commodities','$','Daily','SPDR Gold Shares ETF daily close; not GC futures or spot gold.','Proxy for gold price direction; sensitive to real yields, dollar, and safe-haven demand.','gold',5,priority=1)
S('SLV.US','Silver proxy · SLV ETF','Commodities','$','Daily','iShares Silver Trust daily close; not SI futures or silver spot.','A gold and industrial demand hybrid.','silver',1.2,priority=1)
S('UUP.US','Dollar proxy · UUP ETF','FX','$','Daily','Invesco DB US Dollar Index Bullish Fund; an ETF proxy, not the ICE DXY futures price.','A broad directional gauge for US dollar index exposure.','dollar',.40)
S('USO.US','Oil proxy · USO ETF','Commodities','$','Daily','United States Oil Fund daily close; futures-roll exposure makes tracking imperfect.','A traded oil proxy, not CL spot or the front-month futures contract.','oil',2)
S('TLT.US','Long bonds · TLT ETF','Rates','$','Daily','iShares 20+ Year Treasury Bond ETF daily close; inverse duration response to yields.','Confirms US long-duration bond market behaviour.','bond_price',2)
S('HYG.US','High-yield · HYG ETF','Risk','$','Daily','iShares iBoxx High Yield Corporate Bond ETF daily close.','Tradeable proxy for US high-yield credit market mood.','market',1.5)

feeds=[
 dict(name='Fed · Monetary policy',url='https://www.federalreserve.gov/feeds/press_monetary.xml',tag='Fed',priority=1),
 dict(name='Fed · All releases',url='https://www.federalreserve.gov/feeds/press_all.xml',tag='Fed',priority=2),
 dict(name='Fed · Speeches',url='https://www.federalreserve.gov/feeds/speeches.xml',tag='Fed',priority=2),
 dict(name='BLS · Latest releases',url='https://www.bls.gov/feed/bls_latest.rss',tag='BLS',priority=1),
 dict(name='ECB · Press releases',url='https://www.ecb.europa.eu/rss/press.html',tag='ECB',priority=1),
 dict(name='Bank of England · News',url='https://www.bankofengland.co.uk/rss/news',tag='BoE',priority=1),
 dict(name='Eurostat · New statistics',url='https://ec.europa.eu/eurostat/api/dissemination/catalogue/rss/en/statistics-update.rss',tag='Eurostat',priority=2),
 dict(name='Bloomberg · Economics headlines',url='https://feeds.bloomberg.com/economics/news.rss',tag='Bloomberg',priority=2),
]
out={'name':'ATLAS / MACRO TERMINAL','version':'1.0','series':D,'feeds':feeds}
Path(__file__).with_name('config.json').write_text(json.dumps(out,indent=2))
print('Wrote',len(D),'series and',len(feeds),'news feeds')
