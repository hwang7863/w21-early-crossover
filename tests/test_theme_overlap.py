import unittest
from datetime import date
from research import owner_theme_pick as m
from research.weekly import last_completed
class T(unittest.TestCase):
    def test_holiday_weeks(self):
        for a,b in((date(2026,12,24),date(2026,12,25)),(date(2026,12,30),date(2027,1,1)),(date(2026,12,29),date(2026,12,25)),(date(2026,12,17),date(2026,12,11)),(date(2026,12,18),date(2026,12,18))):self.assertEqual(last_completed(a),b)
    def test_freshness_skips_closed_days(self):
        from datetime import datetime
        from research.holdings_check import freshness
        self.assertEqual(freshness(date(2026,12,24),datetime(2026,12,28,21,50))["missing_weekdays"],1)
        self.assertTrue(freshness(date(2026,12,30),datetime(2027,1,3,21,0))["ok"])
    def test_overlap(self):
        log=[dict(date="2026-12-14",themes=[dict(stocks=[["가",10],["나",-5],["다",9]])]),dict(date="2026-12-28",themes=[dict(stocks=[["라",9]])])]
        r=lambda n,**k:dict(dict(name=n,code=n,close=5000,market_cap_eok=2000,tide_ok=True,cross="crossed",gap5_pct=3,owner_points=2),**k)
        o=m.overlap([r("가"),r("나"),r("다",gap5_pct=40),r("라")],log,date(2026,12,24),[dict(code="가",rule="w21_cross20")])
        self.assertEqual([(x["name"],x["theme_dates"],x["ours"]) for x in o],[("가",["2026-12-14"],["w21_cross20"])])
if __name__=="__main__":unittest.main()
