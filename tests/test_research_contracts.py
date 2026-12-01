import unittest
from datetime import date,timedelta
from research.weekly import scan
from research.compare import compare
from research.revival import revival_features
from research.fundamentals import features

class TestResearchContracts(unittest.TestCase):
    def test_scan_to_compare(self):
        start=date(2025,1,6)
        closes=[100]*5+[90]*5+[70]*5+[50]*6+[55,60,65,70,75]
        # Make final 5-week average cross upward this week.
        closes[-1]=130
        cal=[start+timedelta(weeks=i,days=j) for i in range(26) for j in range(5)]
        rows=[dict(date=d,code="A",open=closes[i//5],high=closes[i//5],low=closes[i//5],close=closes[i//5],turnover=100) for i,d in enumerate(cal)]
        signals=scan(rows,cal,cal[-1],20)
        self.assertEqual(len(signals),1)
        self.assertEqual(signals[0]["medium"],20)
        self.assertEqual(signals[0]["phase"],"cross")
        result=compare(signals,[],{})
        self.assertEqual(len(result),1)
    def test_revival_missing_and_future(self):
        w=date(2025,6,6)
        h={(w-timedelta(weeks=i),"S"):dict(leading=i in (0,3),rs3=.1 if i==0 else .01) for i in range(5)}
        self.assertTrue(revival_features(w,"S",h)["revived"])
        h[w+timedelta(weeks=1),"S"]=dict(leading=False,rs3=-1)
        self.assertTrue(revival_features(w,"S",h)["revived"])
        del h[w-timedelta(weeks=2),"S"]
        self.assertIsNone(revival_features(w,"S",h))
    def test_future_restatement(self):
        w=date(2025,6,6)
        common=dict(code="A",scope="CFS",verified=True,year=2025,quarter=1,revenue=100,currency="KRW",period_basis="standalone_quarter")
        a=dict(common,receipt="1",available_on=w,operating_profit=10)
        b=dict(common,receipt="2",available_on=w+timedelta(days=1),operating_profit=-10)
        self.assertEqual(features([a,b],"A",w)["operating_profit"],10)
        self.assertEqual(features([a,b],"A",w+timedelta(days=1))["operating_profit"],-10)
if __name__=="__main__": unittest.main()
