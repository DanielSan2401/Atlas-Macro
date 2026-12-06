"""Persist source-linked ATLAS macro events across scheduled refreshes.

Only newly observed source periods and newly indexed Fed speeches create events.
Changes are NOT compared with analyst expectations. No invented releases.
"""
from __future__ import annotations
from datetime import date, datetime, timezone

ECONOMIC_IDS = {
    "CPIAUCSL","CPILFESL","PCEPI","PCEPILFE","PPIACO","PAYEMS","UNRATE",
    "ICSA","JTSJOL","INDPRO","RSAFS","GDPC1","UMCSENT","M2SL",
    "NFCI","STLFSI4","WALCL","WRESBAL","RRPONTSYD","WTREGEN",
}
PRIORITY_IDS = {
    "CPIAUCSL","CPILFESL","PCEPI","PCEPILFE","PAYEMS","UNRATE",
    "ICSA","GDPC1","RSAFS","JTSJOL",
}

def detect_events(meta, previous, series, quality, fed_speak, now=None):
    """Compare published source histories against previous ATLAS collection."""
    now = now or datetime.now(timezone.utc)
    today = now.date()
    earlier = previous.get("series", {})
    events = []
    for m in meta:
        key = m["id"]
        if key not in ECONOMIC_IDS: continue
        q = quality.get(key, {})
        if q.get("state") not in ("ok",): continue
        old = earlier.get(key, [])
        new = series.get(key, [])
        if not old or len(new)<2 or new[-1][0] <= old[-1][0]: continue
        observed = date.fromisoformat(new[-1][0])
        if (today-observed).days > {"Weekly":35,"Monthly":115,"Quarterly":200}.get(m.get("frequency"),115):
            continue
        now_value = new[-1][1]
        previous_value = new[-2][1]
        shift = round(now_value-previous_value,5)
        trend = None
        if len(new)>=6:
            recent = sum(v for d,v in new[-3:])/3
            prior = sum(v for d,v in new[-6:-3])/3
            trend = {"recent_three_mean":round(recent,4),
                     "previous_three_mean":round(prior,4),
                     "difference":round(recent-prior,4)}
        events.append({
            "id":f"release:{key}:{new[-1][0]}", "kind":"release",
            "event_date":new[-1][0], "detected_at":now.isoformat(timespec="seconds"),
            "title":m["name"], "series_id":key, "source":m["source"],
            "source_url":m.get("source_url",""),
            "current":now_value, "prior":previous_value, "change":shift,
            "unit":m["unit"], "trend":trend,
            "level":"HIGH" if key in PRIORITY_IDS else "WATCH",
            "note":"New reference period; NOT a release surprise versus consensus. Values may be revised.",
        })

    old_speech_ids = {s.get("id") for s in previous.get("fed_speak",{}).get("speeches",[])
                      if isinstance(s,dict)}
    for speech in fed_speak.get("speeches",[]):
        if not speech.get("id") or speech["id"] in old_speech_ids:continue
        try:
            spoken = date.fromisoformat(speech["date"])
        except (ValueError,KeyError):continue
        if (today-spoken).days<0 or (today-spoken).days>14:continue
        signal=speech.get("signal") or {}
        events.append({
            "id":"speech:"+speech["id"],"kind":"fed_speech","event_date":speech["date"],
            "detected_at":now.isoformat(timespec="seconds"),"title":speech.get("title","Fed remarks"),
            "speaker":speech.get("speaker","Fed official"),"source":speech.get("source","Federal Reserve"),
            "source_url":speech.get("url",""),"stance":signal.get("stance","Unrated"),
            "confidence":signal.get("confidence","No explicit rate preference detected"),
            "level":"HIGH" if signal else "WATCH",
            "note":("Provisional automated policy-language match; verify original transcript."
                    if signal else "New remarks indexed; no new rate preference inferred."),
        })
    return sorted(events,key=lambda e:(e["detected_at"],e["id"]))

def merge_events(old, new):
    by_id={e["id"]:e for e in old if isinstance(e,dict) and e.get("id")}
    for e in new:by_id[e["id"]]=e
    return sorted(by_id.values(),key=lambda e:(e.get("detected_at",""),e["id"]),reverse=True)[:2500]

def telegram_lines(events, max_events=7):
    lines=[]
    for e in events[:max_events]:
        if e["kind"]=="release":
            current=e.get("current")
            move=e.get("change")
            lines.append(f"• {e['title']} ({e['event_date']}): {current:g} {e['unit']}; "+
                         f"change {move:+g} vs previous period. [ATLAS]")
        elif e["kind"]=="fed_speech":
            lines.append(f"• FED {e['speaker']} ({e['event_date']}): {e['title'][:75]} "+
                         f"| stance: {e['stance']} (review original)")
            if e.get("source_url"):lines.append(e["source_url"])
    return lines
