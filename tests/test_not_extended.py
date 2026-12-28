import unittest,random
from unittest.mock import patch
from datetime import date,timedelta
from research import exploratory_not_extended as m
def R(k,net):return dict(week=str(date(2024,1,5)+timedelta(days=7*k)),net=net)
class T(unittest.TestCase):
    def test_features_use_only_signal_week_and_before(self):
        b=[dict(close=100.) for _ in range(30)]+[dict(close=120.),dict(close=999.)]
        with patch.object(m.nr,"week_features",lambda b,i:{"r4":b[i]["close"]/b[i-4]["close"]}):f=m.week_features(b,30)
        self.assertAlmostEqual(f["r1"],1.2);self.assertAlmostEqual(f["ext20"],120/101)
        self.assertFalse(m.kept("W10",f));self.assertTrue(m.kept("M20",f));self.assertFalse(m.kept("E15",f))
    def test_diff_p(self):
        r=random.Random(3);a=[R(k,.05+r.gauss(0,.02)) for k in range(100)];b=[R(k,-.05+r.gauss(0,.02)) for k in range(100)]
        self.assertLess(m.diff_p(a,b,boot=300),.01);self.assertGreater(m.diff_p(b,a,boot=300),.99)
        c=[R(k,r.gauss(0,.1)) for k in range(100)];self.assertGreater(m.diff_p(c,c,boot=300),.99)   # a tie is not an improvement
if __name__=="__main__":unittest.main()
