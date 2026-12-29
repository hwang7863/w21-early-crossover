import unittest
from datetime import date,timedelta
from research.holdings_check import check,candidates

class TestHoldings(unittest.TestCase):
    def setUp(self):
        d0=date(2026,12,14);self.cal=[d0+timedelta(days=i) for i in range(80) if (d0+timedelta(days=i)).weekday()<5]
        self.pos={d:i for i,d in enumerate(self.cal)}
    def series(self,closes,highs=None):
        highs=highs or [c*1.01 for c in closes]
        return [dict(date=d,open=c,high=h,low=c*.99,close=c,turnover=1.0) for d,c,h in zip(self.cal,closes,highs)]
    def h(self,**k):return dict(dict(code="KOSDAQ:000001",buy_date="2026-12-14",buy_price=100),**k)
    def test_hold(self):
        r=check(self.h(),self.series([100,101,102]),self.cal,self.pos,self.cal[2])
        self.assertEqual(r["action"],"hold");self.assertEqual(r["sessions_held"],2);self.assertEqual(r["target_price"],round(120/.995))
    def test_target(self):
        r=check(self.h(),self.series([100,110,125]),self.cal,self.pos,self.cal[2])
        self.assertEqual(r["action"],"sell_target")
    def test_weekly_stop_pending_on_friday(self):
        s=self.series([100,98,95,94,92])  # Mon..Fri, Friday close -8%
        r=check(self.h(),s,self.cal,self.pos,self.cal[4]);self.assertEqual(r["action"],"sell_stop")
    def test_weekly_stop_executed(self):
        s=self.series([100,98,95,94,92,91])
        r=check(self.h(),s,self.cal,self.pos,self.cal[5]);self.assertEqual(r["action"],"sell_stop");self.assertIn("exit_date",r)
    def test_stagnant_switch_review_only_with_candidate(self):
        s=self.series([100,101,100,102,101,100,101,100,102,101,101,100])
        cand=[dict(code="KOSPI:000002",name="B")]
        self.assertEqual(check(self.h(),s,self.cal,self.pos,self.cal[11],switch_candidates=cand)["action"],"switch_review")
        self.assertEqual(check(self.h(),s,self.cal,self.pos,self.cal[11])["action"],"hold")
    def test_plus15_note(self):
        hw=dict(uptrend_rebreak=dict(earnings_improving=dict(yes=dict(n=91,reach20=.82,sell_now_mean=.163,hold_mean=.17),no=dict(n=1))))
        r=check(self.h(),self.series([100,110,116]),self.cal,self.pos,self.cal[2],earnings="improving",halfway=hw)
        self.assertEqual(r["notes"][0]["kind"],"plus15_zone");self.assertEqual(r["notes"][0]["n"],91)
    def test_no_data(self):
        self.assertEqual(check(self.h(buy_date="2027-01-04"),self.series([100]),self.cal,self.pos,self.cal[0])["action"],"no_data")
    def test_candidates_rank(self):
        log=dict(entries={"a":dict(rule="uptrend_rebreak",code="A",signal_date="2026-12-11",kind="other",attention=False,earnings="improving"),
            "b":dict(rule="uptrend_rebreak",code="B",signal_date="2026-12-11",kind="leader",attention=True,earnings="improving"),
            "c":dict(rule="uptrend_rebreak",code="C",signal_date="2026-12-04",kind="leader",attention=True,earnings="improving")})
        c=candidates(log,date(2026,12,14));self.assertEqual([x["code"] for x in c],["B","A"])
if __name__=="__main__":unittest.main()

class FreshScore(unittest.TestCase):
    def test_freshness(self):
        from datetime import datetime,date
        from research.holdings_check import freshness
        self.assertTrue(freshness(date(2026,12,11),datetime(2026,12,14,10,0))["ok"])        # Monday morning, Friday data
        self.assertEqual(freshness(date(2026,12,11),datetime(2026,12,15,10,0))["missing_weekdays"],1)
        self.assertEqual(freshness(date(2026,12,11),datetime(2026,12,15,20,0))["missing_weekdays"],2)
    def test_scorecard(self):
        from research.holdings_check import scorecard
        e=lambda n:dict(rule="uptrend_rebreak",status="closed",outcomes={"t20_w10":dict(status="measured",net=n)})
        log={"entries":{str(i):e(0.1 if i%2 else -0.05) for i in range(30)}}
        s=scorecard(log);self.assertEqual(s["closed"],30);self.assertAlmostEqual(s["hit_rate"],0.5);self.assertAlmostEqual(s["mean_net"],0.025)
        self.assertNotIn("hit_rate",scorecard({"entries":{"a":e(0.1)}}))

class OwnerPicks(unittest.TestCase):
    def test_named_theme_window(self):
        from research.forward_log import named_theme
        self.assertIn("퓨리오사AI / 창투사",named_theme("미래에셋벤처투자","2026-12-20"))
        self.assertEqual(named_theme("미래에셋벤처투자","2027-02-01"),[])
        self.assertNotIn("퓨리오사AI / 창투사",named_theme("미래에셋벤처투자","2026-12-10"))  # listed 2026-12-14: must not be seen earlier
        self.assertEqual(named_theme("미래에셋벤처투자","2026-11-23"),[])  # before the first table (2026-11-24)
