import unittest
from datetime import date
from research.hw520_scan import attach_earnings
class T(unittest.TestCase):
    def test_attach(self):
        f=dict(year=2026,quarter=3,operating_growth_yoy=-.1,revenue_growth_yoy=.02,turnaround_yoy=False,turnaround_qoq=False)
        x=[dict(code="KOSPI:1"),dict(code="KOSPI:2")];attach_earnings(x,date(2026,12,24),lambda c,d:f if c=="1" else None)
        self.assertEqual((x[0]["earnings"],x[0]["earnings_quarter"],x[0]["operating_growth_yoy"]),("not_improving","2026Q3",-.1));self.assertIsNone(x[1]["earnings"])
if __name__=="__main__":unittest.main()
