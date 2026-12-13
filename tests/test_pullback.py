import unittest
from datetime import date,timedelta
from research.exploratory_pullback import patterns

def bars(closes):
    return [dict(week=date(2023,1,6)+timedelta(days=7*k),close=c,high=c*1.02,low=c*.98,turnover=1.0) for k,c in enumerate(closes)]

class TestPatterns(unittest.TestCase):
    def test_uptrend_rebreak(self):
        # long rise, rest above the 20w line (5w dips under 10w), then a re-break
        closes=[100+k for k in range(50)]+[150+3*k for k in range(15)]+[192,188,186,185,186,188,195,205]
        found=[p for i,p,_ in patterns(bars(closes))]
        self.assertIn("uptrend_rebreak",found)
        self.assertNotIn("bottom_first",found)
    def test_bottom_first(self):
        closes=[300]*20+[300-5*k for k in range(1,41)]+[100]*9+[104,112]
        found=[(i,p,inf) for i,p,inf in patterns(bars(closes))]
        self.assertIn("bottom_first",[p for _,p,_ in found])
        self.assertTrue(all(inf["long_trend_down"] for _,p,inf in found if p=="bottom_first"))
    def test_short_history(self):
        self.assertEqual(patterns(bars([100]*40)),[])
if __name__=="__main__":unittest.main()
