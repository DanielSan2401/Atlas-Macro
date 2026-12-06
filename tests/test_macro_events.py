import sys
from pathlib import Path
from datetime import datetime, timezone
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from macro_events import detect_events, merge_events, telegram_lines

NOW=datetime(2026,12,6,9,27,tzinfo=timezone.utc)
META=[
 {"id":"PAYEMS","name":"US nonfarm payroll change","unit":"k jobs","source":"FRED:PAYEMS","source_url":"https://fred.stlouisfed.org/series/PAYEMS","frequency":"Monthly"},
 {"id":"ICSA","name":"Initial jobless claims","unit":"k claims","source":"FRED:ICSA","source_url":"https://fred.stlouisfed.org/series/ICSA","frequency":"Weekly"},
]
OLD={"series":{"PAYEMS":[["2026-09-01",3],["2026-10-01",144]],"ICSA":[["2026-11-21",191]]},
     "fed_speak":{"speeches":[{"id":"already","date":"2026-11-20"}]}}
CURRENT={"PAYEMS":[["2026-09-01",3],["2026-10-01",144],["2026-11-01",-6]],
         "ICSA":[["2026-11-21",191],["2026-11-28",181]]}
Q={"PAYEMS":{"state":"ok"},"ICSA":{"state":"ok"}}
class MacroEventTests(unittest.TestCase):
 def test_new_periods_are_not_consensus_surprises(self):
  ev=detect_events(META,OLD,CURRENT,Q,{"speeches":[]},NOW)
  self.assertEqual({x["series_id"] for x in ev},{"PAYEMS","ICSA"})
  pay=next(x for x in ev if x["series_id"]=="PAYEMS")
  self.assertEqual(pay["current"],-6)
  self.assertEqual(pay["change"],-150)
  self.assertIn("NOT",pay["note"])
 def test_same_period_never_repeats(self):
  last={"series":CURRENT,"fed_speak":{"speeches":[]}}
  self.assertEqual(detect_events(META,last,CURRENT,Q,{"speeches":[]},NOW),[])
 def test_failed_or_stale_source_cannot_notify(self):
  bad={"PAYEMS":{"state":"source_error"},"ICSA":{"state":"stale"}}
  self.assertEqual(detect_events(META,OLD,CURRENT,bad,{"speeches":[]},NOW),[])
 def test_new_fed_speech_uses_official_reference(self):
  fed={"speeches":[
    {"id":"already","date":"2026-11-20"},
    {"id":"speech2","date":"2026-12-05","speaker":"Board Governor","title":"Economic outlook",
     "source":"Federal Reserve Board","url":"https://www.federalreserve.gov/newsevents/speech/test.htm","signal":None}
  ]}
  out=detect_events(META,{"series":CURRENT,"fed_speak":OLD["fed_speak"]},CURRENT,Q,fed,NOW)
  self.assertEqual(len(out),1)
  self.assertEqual(out[0]["kind"],"fed_speech")
  self.assertEqual(out[0]["stance"],"Unrated")
  self.assertEqual(out[0]["level"],"WATCH")
 def test_merge_preserves_first_notice_and_deduplicates(self):
  e={"id":"release:PAYEMS:2026-11-01","kind":"release","detected_at":NOW.isoformat()}
  self.assertEqual(len(merge_events([e],[e])),1)
 def test_telegram_has_numbers_not_claimed_surprises(self):
  ev=detect_events(META,OLD,CURRENT,Q,{"speeches":[]},NOW)
  text=" ".join(telegram_lines(ev))
  self.assertIn("-6",text)
  self.assertIn("previous period",text)
if __name__=="__main__":unittest.main()
