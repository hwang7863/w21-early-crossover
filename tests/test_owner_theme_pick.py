import unittest
from datetime import date,timedelta
from research import owner_theme_pick as o
def bars(c,t):
    d=date(2024,1,5);return [dict(week=d+timedelta(days=7*k),high=x*1.01,low=x*.99,close=x,turnover=v) for k,(x,v) in enumerate(zip(c,t))]
class T(unittest.TestCase):
    def test_shape(self):
        c=[50]*50+[50,60,75,90,100]+[85,70,65]+[64]*10+[66,70]
        t=[5]*50+[30]*5+[8]*3+[2]*10+[3,9]
        r=o.check(bars(c,t),len(c)-1)
        self.assertTrue(r["rise_settle"]);self.assertTrue(r["strong_rise"]);self.assertTrue(r["quiet"])
        self.assertAlmostEqual(r["gap5_pct"],round((70/((64*3+66+70)/5)-1)*100,1));self.assertGreater(r["up_8w_pct"],0)
        self.assertIn(r["cross"],("crossed","about","above","below"))
if __name__=="__main__":unittest.main()
