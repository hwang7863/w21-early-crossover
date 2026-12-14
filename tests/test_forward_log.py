import unittest
from datetime import date,timedelta
from research import forward_log as fl

class TestOutcome(unittest.TestCase):
    def setUp(self):
        self.cal=[date(2026,12,14)+timedelta(days=i) for i in range(70) if (date(2026,12,14)+timedelta(days=i)).weekday()<5]
        self.pos={d:i for i,d in enumerate(self.cal)}
    def series(self,path):
        return [dict(date=d,open=o,high=o*1.02,low=o*0.98,close=o,turnover=1.0) for d,o in zip(self.cal,path)]
    def test_weekly_rule_enters_next_open_and_stays_open(self):
        s=self.series([100,101,102,103,104])
        e=dict(rule="w21_cross",code="A",signal_date="2026-12-11")
        fl.update_outcome(e,s,self.cal,self.pos)
        self.assertEqual((e["entry_date"],e["entry"],e["status"]),("2026-12-14",100,"open"))
    def test_closed_when_target_hit(self):
        s=self.series([100,110,125,130]+[130]*40)
        e=dict(rule="w21_cross",code="A",signal_date="2026-12-11")
        fl.update_outcome(e,s,self.cal,self.pos)
        self.assertEqual(e["status"],"closed");self.assertEqual(e["outcomes"]["t20_nostop"]["reason"],"target_gap")
    def test_breakout_not_filled(self):
        s=self.series([100]*10)
        e=dict(rule="breakout_conf",code="A",signal_date="2026-12-14",limit=150)
        fl.update_outcome(e,s,self.cal,self.pos)
        self.assertEqual(e["status"],"not_filled")
    def test_key_stable(self):
        self.assertEqual(fl.key(dict(rule="r",code="c",signal_date="d")),"r|c|d")
class TestMarketCaution(unittest.TestCase):
    def test_state_on(self):
        days=[date(2026,12,7)+timedelta(days=i) for i in range(5)]
        st=[dict(M3=i>2,M5=False) for i in range(5)]
        self.assertTrue(fl.state_on((days,st,None),date(2026,12,13))["M3"])
        self.assertFalse(fl.state_on((days,st,None),date(2026,12,8))["M3"])
        self.assertIsNone(fl.state_on((days,st,None),date(2026,12,1)))
if __name__=="__main__":unittest.main()
