import unittest
from datetime import date,timedelta
from research.exploratory_stop_grid import sim
from research.exploratory_albatross import sim as asim
def mk(bars):
    d0=date(2024,1,1);cal=[d0+timedelta(days=i) for i in range(len(bars))]
    return [dict(date=d,open=o,high=h,low=l,close=c) for d,(o,h,l,c) in zip(cal,bars)],{d:i for i,d in enumerate(cal)},cal
class T(unittest.TestCase):
    def test_daily_stop(self):
        s,pos,cal=mk([(100,101,99,100),(100,100,92,93)]+[(93,93,93,93)]*40)
        self.assertEqual(sim(s,0,100,pos,cal,"daily_5")["reason"],"stop")
        self.assertAlmostEqual(sim(s,0,100,pos,cal,"daily_5")["net"],.95*.995-1)
        self.assertEqual(sim(s,0,100,pos,cal,"daily_10")["reason"],"time")
        self.assertEqual(sim(s,0,100,pos,cal,"none")["reason"],"time")
    def test_weekly10_matches_albatross_base(self):
        import random;random.seed(3);p=100;bars=[]
        for _ in range(45):
            o=p;c=p*(1+random.uniform(-.06,.06));bars.append((o,max(o,c)*1.01,min(o,c)*.99,c));p=c
        s,pos,cal=mk(bars)
        a=sim(s,0,100,pos,cal,"weekly_10");b=asim(s,0,100,pos,cal,"base")
        self.assertAlmostEqual(a["net"],b["net"]);self.assertEqual(a["sessions"],b["sessions"])
if __name__=="__main__":unittest.main()
