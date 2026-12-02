import unittest
from datetime import date,timedelta
from research.backtest import run

class Integration(unittest.TestCase):
    def fixture(self):
        start=date(2022,1,3)
        closes=[100]*5+[90]*5+[70]*5+[50]*6+[55,60,65,70,130]+[130]*4
        cal=[start+timedelta(weeks=i,days=j) for i in range(len(closes)) for j in range(5)]
        rows=[dict(date=d,code="A",open=closes[i//5],high=closes[i//5],low=closes[i//5],close=closes[i//5],turnover=100,tradable=True,price_basis="verified_adjusted",adjustment_source="synthetic fixture only",quality="ok_adjusted") for i,d in enumerate(cal)]
        return rows,cal
    def test_pipeline(self):
        rows,cal=self.fixture()
        x=run(rows,cal,[],[],{},cal[-1],cost=.005)
        for n in (20,21):
            a=next(y for y in x["report"] if y["medium"]==n and y["model"]=="A1_cross_base")
            self.assertEqual(a["measured"],1)
            self.assertAlmostEqual(a["mean_return"],-.005)
            b=next(y for y in x["report"] if y["medium"]==n and y["model"]=="P1_bottom_profit")
            self.assertGreaterEqual(b["unknown_condition"],1)
            p=next(y for y in x["policy_report"] if y["medium"]==n and y["model"]=="A1_cross_base" and y["policy"]=="T1_time")
            self.assertAlmostEqual(p["mean_return"],a["mean_return"])
    def test_raw_blocked(self):
        rows,cal=self.fixture()
        rows[0]["price_basis"]="raw"
        with self.assertRaises(ValueError):run(rows,cal,[],[],{},cal[-1])
    def test_holdout_locked(self):
        with self.assertRaises(ValueError):run([],[],[],[],{},date(2026,1,1),period="holdout")
if __name__=="__main__":unittest.main()
