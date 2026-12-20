import unittest
from datetime import date
from fed_speak import meeting
class FedCycleTests(unittest.TestCase):
    def test_next_cycle(self):
        m=meeting(date(2026,12,20))
        self.assertEqual(m["previous_end"],"2026-12-09")
        self.assertEqual(m["start"],"2027-01-26")
        self.assertEqual(m["end"],"2027-01-27")
    def test_prior_to_december(self):
        self.assertEqual(meeting(date(2026,12,6))["start"],"2026-12-08")
if __name__=="__main__":unittest.main()
