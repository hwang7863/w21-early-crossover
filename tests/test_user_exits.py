import unittest
from datetime import date,timedelta
from research.exits import simulate
from research import exploratory_user_exits as ue

def bars(path):
    days=[date(2024,1,8)+timedelta(days=i) for i in range(len(path))]
    prices={("A",d):dict(open=o,high=h,low=l,close=c,tradable=True) for d,(o,h,l,c) in zip(days,path)}
    return days,prices

class TestSchedule(unittest.TestCase):
    def test_step_down_target_hits_lower_level_later(self):
        flat=[(100,104,99,101)]*12
        days,prices=bars(flat+[(101,108,100,107)])  # +8% high on session 13
        sig=dict(code="A",week=date(2024,1,7))
        r=simulate(sig,days,prices,hold=30,schedule=((1,.20),(11,.05)),cost=0)
        self.assertEqual((r["reason"],r["sessions"]),("target",13))
        self.assertAlmostEqual(r["net"],.05)
        self.assertEqual(simulate(sig,days,prices,hold=30,target=.20,cost=0)["status"],"incomplete_horizon")
    def test_fixed_target_unchanged(self):
        days,prices=bars([(100,104,99,101)]*5)
        sig=dict(code="A",week=date(2024,1,7))
        self.assertEqual(simulate(sig,days,prices,hold=5,target=.03,cost=0)["sessions"],1)
    def test_three_percent_stop(self):
        days,prices=bars([(100,101,96,97)])
        r=simulate(dict(code="A",week=date(2024,1,7)),days,prices,hold=30,target=.10,stop=.03,cost=0)
        self.assertEqual(r["reason"],"stop");self.assertAlmostEqual(r["net"],-.03)
    def test_bad_schedule(self):
        with self.assertRaises(ValueError):simulate(dict(code="A",week=date(2024,1,7)),[],{},schedule=((2,.1),))

class TestScan(unittest.TestCase):
    def test_ranking_uses_development_only(self):
        ev=[]
        for i in range(400):
            good=i%2==0
            for period in ("development","validation"):
                net=.05 if (good and period=="development") else -.02
                o=dict(status="measured",net=net,reason="target" if net>0 else "time",sessions=5,ambiguous=False)
                ev.append(dict(period=period,features=dict(drawdown=i/400,rebound=.1,turnover_ratio=1+(i%7),sma_gap=.01,market_return4=.0,market_breadth=.5,market="KOSDAQ" if good else "KOSPI",medium=21,revival_laggard=None),outcomes={"p":o}))
        s=ue.scan(ev,"p",min_dev=50)
        top=s["top_by_development_mean"][0]
        self.assertIn("market=KOSDAQ",top["condition"])
        self.assertLess(top["validation"]["mean_return"],0)

    def test_policy_names(self):
        n=[x for x,_ in ue.policies()]
        self.assertIn("t10_s3_h30",n);self.assertIn("step20_15_10_5_s3_h30",n);self.assertEqual(len(n),len(set(n)));self.assertIn("t20_s5_h30",n)
if __name__=="__main__":unittest.main()

class TestIndexTrend(unittest.TestCase):
    def test_trend_uses_past_only(self):
        cal=[date(2024,1,1)+timedelta(days=i) for i in range(130)]
        rows=[]
        for k in range(120):
            for i,d in enumerate(cal):
                c=100*(1.01**i if i<110 else 1.01**110*0.9**(i-110))
                rows.append(dict(code=f"KOSPI:{k:03d}",date=d,close=c))
        t=ue.index_trend(rows,cal)
        self.assertTrue(ue.trend_at(t,"KOSPI",cal[105])["index_above_ma100"])
        self.assertFalse(ue.trend_at(t,"KOSPI",cal[125])["index_above_ma20"])
        self.assertIsNone(ue.trend_at(t,"KOSPI",cal[10])["index_above_ma20"])
        self.assertIsNone(ue.trend_at(t,"KOSDAQ",cal[50])["index_above_ma20"])

class TestWeeklyStop(unittest.TestCase):
    def setUp(self):
        self.cal=[date(2024,1,8)+timedelta(days=i) for i in range(60) if (date(2024,1,8)+timedelta(days=i)).weekday()<5]
    def prices(self,closes):
        return {("A",d):dict(open=c,high=c*1.01,low=c*0.95,close=c,tradable=True) for d,c in zip(self.cal,closes)}
    def test_daily_dip_does_not_stop_but_weekly_close_does(self):
        closes=[100,99,93,98,99]+[95,92,90,89,88]+[80]*30   # week 1 dips 7% intraday-ish, closes 99
        wk={("A",date(2024,1,12)):(99,None,None),("A",date(2024,1,19)):(88,None,None)}
        r=ue.simulate_weekly(dict(code="A",week=date(2024,1,7)),self.cal,self.prices(closes),wk,21,rule=.10,cost=0)
        self.assertEqual((r["reason"],r["sessions"]),("weekly_stop",11))
        self.assertAlmostEqual(r["net"],-.20)  # executed at next open (80), gap risk kept
    def test_ma_rule_and_target(self):
        closes=[100]*5+[121]+[100]*30
        wk={("A",date(2024,1,12)):(100,101,101)}
        r=ue.simulate_weekly(dict(code="A",week=date(2024,1,7)),self.cal,self.prices(closes),wk,21,rule="ma",cost=0)
        self.assertEqual((r["reason"],r["sessions"]),("target_gap",6))
    def test_missing_week_unresolved(self):
        r=ue.simulate_weekly(dict(code="A",week=date(2024,1,7)),self.cal,self.prices([100]*40),{},21,cost=0)
        self.assertEqual(r["status"],"unresolved_week")
