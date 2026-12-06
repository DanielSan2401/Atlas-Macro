"""ATLAS per-source automatic data-quality gates. Single-source checks are not independent verification."""
from datetime import date
import math

# Observation dates normally mark the START of a reference period. Publication can lag it substantially.
# These are conservative calendar-day age flags, not release-calendar guarantees.
FRESH_LIMITS = {"Daily": 7, "Weekly": 25, "Monthly": 95, "Quarterly": 200}
UNIT_SPECS = {
    "ICSA": (0.001, "k claims", "raw"),
    "PAYEMS": (1, "k jobs", "diff"),
    "JTSJOL": (0.001, "m jobs", "raw"),
    "WALCL": (0.001, "$bn", "raw"),
    "WRESBAL": (0.001, "$bn", "raw"),
    "WTREGEN": (0.001, "$bn", "raw"),
}
# Broad error-catch bounds, not forecasts; never replace the feed with an estimate.
BOUNDS = {
    "ICSA": (40,3000), "PAYEMS": (-6000,6000), "UNRATE": (0,35),
    "SP500": (100,100000), "NASDAQCOM": (100,150000),
    "DJIA": (100,200000), "VIXCLS": (0,200),
    "EFFR": (-5,40), "SOFR": (-5,40),
    "DGS2": (-5,40), "DGS5": (-5,40), "DGS10": (-5,40), "DGS30": (-5,40),
}
def check_config(m):
    key=m["id"]
    if m["source"] not in ("FRED:"+key, "STOOQ:"+key):
        raise ValueError("Source ID mismatch: "+key)
    if m["frequency"] not in FRESH_LIMITS: raise ValueError("Invalid frequency: "+key)
    if m["transform"] not in ("raw","diff","yoy","qoq_annualized"):
        raise ValueError("Unrecognised transform: "+key)
    scale=float(m.get("scale",1))
    if not math.isfinite(scale) or scale<=0: raise ValueError("Invalid scale: "+key)
    if key in UNIT_SPECS and (scale,m["unit"],m["transform"])!=UNIT_SPECS[key]:
        raise ValueError("Source-to-display units disagree: "+key)

def validate(m, values, source_error=None, raw=None, today=None):
    today=today or date.today()
    q={"state":"ok","source":m.get("source"),"source_url":m.get("source_url"),
       "checked_at":today.isoformat(),"cross_check":"single_source","observation_date":None,
       "note":"Series ID, unit, date, format and arithmetic checked; NOT a live trading quote."}
    try:
        check_config(m)
        if source_error:
            q["state"]="source_error";q["note"]=str(source_error)[:190]
            if values: q["observation_date"]=values[-1][0]
            return q
        if not values: raise ValueError("No available observations")
        prev=None
        for x in values:
            d=date.fromisoformat(x[0])
            if d>today or (prev is not None and d<=prev): raise ValueError("Future or unsorted date")
            if not math.isfinite(float(x[1])): raise ValueError("Non-finite value")
            prev=d
        last=values[-1]
        q["observation_date"]=last[0]
        low,high=BOUNDS.get(m["id"],(-1e15,1e15))
        if not low<=last[1]<=high: raise ValueError("Value outside broad plausibility limits")
        if raw is not None:
            if not raw: raise ValueError("Empty upstream raw response")
            t=m["transform"];scale=float(m.get("scale",1))
            if t=="raw":
                expected=raw[-1][1]*scale
            elif t=="diff":
                if len(raw)<2: raise ValueError("No prior month for difference")
                expected=(raw[-1][1]-raw[-2][1])*scale
            elif t=="qoq_annualized":
                if len(raw)<2 or raw[-2][1]==0:raise ValueError("Missing quarter base")
                expected=((raw[-1][1]/raw[-2][1])**4-1)*100
            else:
                base=next((v for d,v in reversed(raw) if d[:7] == str(int(last[0][:4])-1)+last[0][4:7]),None)
                current=next((v for d,v in reversed(raw) if d==last[0]),None)
                if base in (None,0) or current is None:raise ValueError("Missing YoY base month")
                expected=(current/base-1)*100
            if abs(last[1]-expected)>max(0.0002,abs(expected)*0.00000001):
                raise ValueError("Independent recalculation disagrees with displayed value")
            if raw[-1][0]>last[0]:
                q["state"]="derived_gap"
                q["note"]="Newest source observation lacks a calculable base; last available derived value is older."
        age=(today-date.fromisoformat(last[0])).days
        q["age_days"]=age
        if age>FRESH_LIMITS[m["frequency"]] and q["state"]=="ok":
            q["state"]="stale";q["note"]="Data source has not published a recent enough observation."
    except (ValueError,TypeError,KeyError,OverflowError,ZeroDivisionError) as exc:
        q["state"]="invalid";q["note"]=str(exc)[:200]
    return q

def verify_payroll_bls(fetch, raw):
    """Independent official BLS CES0000000001 levels, when BLS API is reachable."""
    try:
        payload=fetch("https://api.bls.gov/publicAPI/v1/timeseries/data/CES0000000001",timeout=12).json()
        if payload.get("status")!="REQUEST_SUCCEEDED":raise ValueError("BLS API did not succeed")
        result=payload.get("Results",{}).get("series",[{}])[0].get("data",[])
        bls={f'{int(x["year"]):04d}-{int(x["period"][1:]):02d}-01':float(str(x["value"]).replace(",",""))
             for x in result if x.get("period","") in {f"M{i:02d}" for i in range(1,13)}}
        if not all(d in bls for d,v in raw[-2:]):
            return "unavailable","BLS independent feed has not published the same two months"
        if any(abs(bls[d]-v)>1 for d,v in raw[-2:]):
            return "mismatch","Independent BLS payroll levels disagree with FRED"
        return "matched","Latest two payroll levels and monthly change match independent BLS API"
    except Exception as exc:
        return "unavailable","Independent BLS API unavailable: "+type(exc).__name__
