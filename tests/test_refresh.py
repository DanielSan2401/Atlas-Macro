import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import refresh

class MathAndParsingTests(unittest.TestCase):
    def test_fred_csv_header(self):
        raw='observation_date,DGS10\n2026-01-01,.\n2026-01-02,4.20\n2026-01-05,4.26\n'
        self.assertEqual(refresh.parse_fred_csv(raw,'DGS10'),[['2026-01-02',4.2],['2026-01-05',4.26]])
    def test_fred_legacy_csv(self):
        self.assertEqual(refresh.parse_fred_csv('DATE,CPIAUCSL\n2024-01-01,100\n','CPIAUCSL'),[['2024-01-01',100]])
    def test_stooq_csv(self):
        s='Date,Open,High,Low,Close,Volume\n2026-11-06,1,2,1,1.5,1000\n'
        self.assertEqual(refresh.parse_stooq_csv(s),[['2026-11-06',1.5]])
    def test_transforms_yoy(self):
        x=[[f'2024-{m:02d}-01',100+m] for m in range(1,13)]+[['2025-01-01',113]]
        p=refresh.transform_points(x,'yoy')
        self.assertEqual(len(p),1)
        self.assertAlmostEqual(p[0][1],(113/101-1)*100,4)
    def test_diff(self):
        self.assertEqual(refresh.transform_points([['2026-01-01',100],['2026-02-01',150]],'diff'),[['2026-02-01',50]])
    def test_annualised_gdp(self):
        x=refresh.transform_points([['2026-01-01',100],['2026-04-01',101]],'qoq_annualized')
        self.assertAlmostEqual(x[0][1],4.0604,4)
    def test_finite_data(self):
        self.assertEqual(refresh.clean_points([['2026-01-01','nan'],['2026-01-02','5.1']]),[['2026-01-02',5.1]])
    def test_news_urgency(self):
        self.assertEqual(refresh.classify_news('FOMC releases monetary policy statement'),'HIGH')
        self.assertEqual(refresh.classify_news('Government unemployment update'),'WATCH')
        self.assertEqual(refresh.classify_news('New department website'),'INFO')

if __name__=='__main__':unittest.main()
