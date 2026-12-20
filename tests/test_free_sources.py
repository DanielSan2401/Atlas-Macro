import unittest
import sys
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from free_sources import BLS_SERIES, parse_bls_payload, parse_fred_api
import refresh

class FreeSourceTests(unittest.TestCase):
    def test_parses_fred_official_json_and_missing(self):
        data={"observations":[{"date":"2026-11-01","value":"159209"},
                             {"date":"2026-12-01","value":"."},
                             {"date":"2026-10-01","value":"159215"}]}
        vals=refresh.clean_points(parse_fred_api(data,"PAYEMS"))
        self.assertEqual(vals,[["2026-10-01",159215.0],["2026-11-01",159209.0]])
        with self.assertRaises(ValueError):parse_fred_api({"error_message":"invalid key"},"PAYEMS")
    def test_bls_monthlies_ignore_annual_averages(self):
        payload={"status":"REQUEST_SUCCEEDED","Results":{"series":[{"seriesID":BLS_SERIES["PAYEMS"],"data":[
            {"year":"2026","period":"M11","value":"159209"},
            {"year":"2026","period":"M10","value":"159215"},
            {"year":"2026","period":"M13","value":"150000"},
            {"year":"2027","period":"M01","value":"999999"}]}]}}
        vals=parse_bls_payload(payload,date(2026,12,20))
        self.assertEqual(vals["PAYEMS"],[["2026-10-01",159215],["2026-11-01",159209]])
        self.assertEqual(refresh.transform_points(vals["PAYEMS"],"diff")[-1][1],-6)
    def test_no_key_falls_back_to_official_bls(self):
        from unittest.mock import patch
        m=next(m for m in refresh.CONF['series'] if m['id']=='PAYEMS')
        with patch.dict("os.environ",{"FRED_API_KEY":""}):
            vals,error,raw,source=refresh.update_series(m,[],{"PAYEMS":[["2026-10-01",159215],["2026-11-01",159209]]})
        self.assertIsNone(error)
        self.assertEqual(source,"BLS_DIRECT")
        self.assertEqual(vals[-1],["2026-11-01",-6])
    def test_no_key_does_not_invent_other_series(self):
        from unittest.mock import patch
        m=next(m for m in refresh.CONF['series'] if m['id']=='DGS10')
        with patch.dict("os.environ",{"FRED_API_KEY":""}):
            vals,error,raw,source=refresh.update_series(m,[["2026-12-01",4.7]],{})
        self.assertIsNotNone(error)
        self.assertIn("FRED_API_KEY",error)
        self.assertEqual(source,"FRED")
        self.assertEqual(vals,[["2026-12-01",4.7]]) # available only as labelled stale cache
    def test_config_has_no_unlicensed_etf_ingestion(self):
        self.assertEqual(len(refresh.CONF["series"]),44)
        self.assertFalse(any(x['source'].startswith('STOOQ:') for x in refresh.CONF["series"]))
if __name__=="__main__":unittest.main()
