import json
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from data_quality import check_config, validate, verify_payroll_bls
import refresh

class FeedValidationTests(unittest.TestCase):
    def setUp(self):
        self.meta=dict(refresh.CONF["series"][0])
        self.meta["id"]="DGS10";self.meta["source"]="FRED:DGS10"
        self.meta["frequency"]="Daily";self.meta["unit"]="%"
        self.meta["transform"]="raw";self.meta["scale"]=1

    def test_all_configured_sources_have_unique_consistent_ids(self):
        meta=refresh.CONF["series"]
        self.assertEqual(len(meta),52)
        self.assertEqual(len({m["id"] for m in meta}),len(meta))
        for m in meta:
            with self.subTest(m=m["id"]):check_config(m)

    def test_claims_are_thousands_not_raw_persons(self):
        claims=next(m for m in refresh.CONF["series"] if m["id"]=="ICSA")
        self.assertEqual(claims["scale"],.001)
        self.assertEqual(claims["unit"],"k claims")
        self.assertEqual(refresh.transform_points([["2026-11-28",181000]],"raw",.001)[-1][1],181)
        quality=validate(claims,[["2026-11-28",181]],raw=[["2026-11-28",181000]],today=__import__("datetime").date(2026,12,6))
        self.assertEqual(quality["state"],"ok")

    def test_reject_bad_claims_units(self):
        m=next(m for m in refresh.CONF["series"] if m["id"]=="ICSA").copy()
        m["scale"]=1
        self.assertEqual(validate(m,[["2026-11-28",181000]],today=__import__("datetime").date(2026,12,6))["state"],"invalid")

    def test_payroll_diff_and_source_date(self):
        m=next(m for m in refresh.CONF["series"] if m["id"]=="PAYEMS")
        raw=[["2026-10-01",159215],["2026-11-01",159209]]
        p=refresh.transform_points(raw,"diff",1)
        self.assertEqual(p[-1],["2026-11-01",-6])
        self.assertEqual(validate(m,p,raw=raw,today=__import__("datetime").date(2026,12,6))["state"],"ok")

    def test_quarantine_bad_arithmetic(self):
        p=[["2026-12-02",5.1],["2026-12-03",20]]
        raw=[["2026-12-02",5.1],["2026-12-03",5.2]]
        self.assertEqual(validate(self.meta,p,raw=raw,today=__import__("datetime").date(2026,12,6))["state"],"invalid")

    def test_future_date_rejected(self):
        self.assertEqual(validate(self.meta,[["2027-01-01",4.0]],today=__import__("datetime").date(2026,12,6))["state"],"invalid")

    def test_failed_source_not_certified(self):
        q=validate(self.meta,[["2026-12-03",5.08]],source_error="403",today=__import__("datetime").date(2026,12,6))
        self.assertEqual(q["state"],"source_error")

    def test_derived_cpi_gap_marked(self):
        m=next(m for m in refresh.CONF["series"] if m["id"]=="CPIAUCSL")
        raw=[["2024-09-01",100],["2025-09-01",103],["2026-09-01",106],
             ["2026-10-01",107]]
        p=refresh.transform_points(raw,"yoy")
        self.assertEqual(validate(m,p,raw=raw,today=__import__("datetime").date(2026,12,6))["state"],"derived_gap")

    def test_independent_bls_matching_and_mismatch(self):
        class Response:
            def json(self):
                return {"status":"REQUEST_SUCCEEDED","Results":{"series":[{"data":[
                    {"year":"2026","period":"M11","value":"159209"},
                    {"year":"2026","period":"M10","value":"159215"}]}]}}
        raw=[["2026-10-01",159215],["2026-11-01",159209]]
        self.assertEqual(verify_payroll_bls(lambda url,timeout:Response(),raw)[0],"matched")
        self.assertEqual(verify_payroll_bls(lambda url,timeout:Response(),[["2026-10-01",159215],["2026-11-01",159204]])[0],"mismatch")

if __name__=="__main__":unittest.main()
