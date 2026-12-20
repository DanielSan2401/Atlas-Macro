"""Official free-source adapters used by ATLAS (never scrape Yahoo Finance).

FRED's published API requires a free user-owned API key. When absent, the
official keyless BLS public API provides a narrow *fallback* for four important
labour/inflation series. BLS is a separate source, never mislabel it as FRED.
"""
from __future__ import annotations
from datetime import date
import math
import re

BLS_SERIES = {
    "PAYEMS":"CES0000000001",      # seasonally adjusted payroll EMPLOYMENT LEVEL (thousands)
    "UNRATE":"LNS14000000",        # seasonally adjusted unemployment rate (%)
    "CPIAUCSL":"CUSR0000SA0",     # CPI-U, all urban, all items, seasonally adjusted INDEX
    "CPILFESL":"CUSR0000SA0L1E", # CPI-U, less food and energy, seasonally adjusted INDEX
}
BLS_URL="https://api.bls.gov/publicAPI/v1/timeseries/data/"
FRED_URL="https://api.stlouisfed.org/fred/series/observations"

def parse_bls_payload(payload, today=None):
    """Parse BLS monthly reference periods, ignoring annual averages/invalid values."""
    today=today or date.today()
    if payload.get("status") != "REQUEST_SUCCEEDED":
        raise ValueError("BLS did not return REQUEST_SUCCEEDED")
    grouped={}
    reverse={v:k for k,v in BLS_SERIES.items()}
    for entry in payload.get("Results",{}).get("series",[]):
        key=reverse.get(entry.get("seriesID"))
        if not key:continue
        bydate={}
        for row in entry.get("data",[]):
            try:
                month=row.get("period","")
                year=int(row.get("year","0"))
                if not re.fullmatch(r"M(?:0[1-9]|1[0-2])",month):continue
                dt=date(year,int(month[1:]),1)
                if dt>today:continue
                val=float(str(row["value"]).replace(",",""))
                if math.isfinite(val):bydate[dt.isoformat()]=round(val,6)
            except (ValueError,TypeError,OverflowError,KeyError):continue
        if bydate:
            grouped[key]=[[d,bydate[d]] for d in sorted(bydate)]
    if not grouped:raise ValueError("BLS returned no valid monthly observations")
    return grouped

def fetch_bls_batch(session, today=None, timeout=22):
    """One keyless official API request per refresh; 10 calendar years maximum."""
    today=today or date.today()
    payload={"seriesid":list(BLS_SERIES.values()),
             "startyear":str(today.year-9),"endyear":str(today.year)}
    resp=session.post(BLS_URL,json=payload,timeout=timeout)
    resp.raise_for_status()
    return parse_bls_payload(resp.json(),today)

def parse_fred_api(payload,series_id):
    """Validate the official FRED API response before applying a transform."""
    if not isinstance(payload,dict) or not isinstance(payload.get("observations"),list):
        raise ValueError("FRED official API has no observations list")
    out=[]
    for x in payload["observations"]:
        try:
            dt=str(x["date"])
            v=float(x["value"])
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}",dt) and math.isfinite(v):out.append([dt,v])
        except (ValueError,KeyError,TypeError):continue
    if not out:raise ValueError("FRED official API returned no valid data for "+series_id)
    return out
