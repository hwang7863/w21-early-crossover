import unittest
from datetime import date,timedelta
from research import exploratory_target as m
class T(unittest.TestCase):
    def test_targets(self):
        d=[x for k in range(120) for x in [date(2024,1,1)+timedelta(days=k)] if x.weekday()<5];pos={y:k for k,y in enumerate(d)}
        s=[dict(code="K:9",date=y,open=100+k,high=100+k,low=100+k,close=100+k,turnover=1) for k,y in enumerate(d)]
        o=m.simulate(s,0,100,("weekly",.10),pos,d);a=m.ALT[("K:9",str(d[0]))]
        self.assertAlmostEqual(a[.20][0],o["net"]);self.assertLess(a[.10][2],a[.15][2]);self.assertLess(a[.15][1],a[.30][1])
        r=m.describe([dict(code="K:9",entry=str(d[0]))]);self.assertEqual(r["0.15"]["n"],1);self.assertEqual(r["0.15"]["win"],1)
if __name__=="__main__":unittest.main()
