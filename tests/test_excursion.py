import unittest
from datetime import date,timedelta
from research.exploratory_excursion import path,summarize

def series(highs,lows):
    d0=date(2024,1,1)
    return [dict(date=d0+timedelta(days=i),open=100,high=h,low=l,close=(h+l)/2) for i,(h,l) in enumerate(zip(highs,lows))]

class TestPath(unittest.TestCase):
    def test_reach_and_run(self):
        s=series([101]*3+[121]+[125]*5+[135]+[101]*60,[99]*70)
        p=path(s,0);self.assertEqual(p["first"][.2],3);self.assertEqual(p["first"][.3],9);self.assertAlmostEqual(p["run_after_20"],135/120)
    def test_stop_before_target(self):
        s=series([101]*2+[105]+[121]+[100]*60,[99,99,89]+[99]*61)
        p=path(s,0);r=summarize([p]);self.assertEqual(r["down10_before_20"],1.0)
    def test_incomplete_ignored(self):
        self.assertEqual(summarize([path(series([101]*5,[99]*5),0)])["n"],0)
if __name__=="__main__":unittest.main()
