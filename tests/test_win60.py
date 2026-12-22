import random,unittest
from datetime import date,timedelta
from research import exploratory_win60 as w
from research.exploratory_breakout import simulate
class T(unittest.TestCase):
    def test_matches_house(self):
        rng=random.Random(3)
        cal=[];d=date(2023,1,2)
        while len(cal)<60:
            if d.weekday()<5:cal.append(d)
            d+=timedelta(days=1)
        pos={d:i for i,d in enumerate(cal)}
        for _ in range(300):
            p=100.0;s=[]
            for d in cal:
                o=p*(1+rng.gauss(0,.02));c=o*(1+rng.gauss(0,.03));h=max(o,c)*(1+abs(rng.gauss(0,.02)));l=min(o,c)*(1-abs(rng.gauss(0,.02)))
                s.append(dict(date=d,open=o,high=h,low=l,close=c));p=c
            k=rng.randrange(0,25);ref=simulate(s,k,s[k]["open"],("weekly",.10),pos,cal)
            got=w.run_exit(w.pack(s,k,pos,cal),.20,.10,30)
            if ref["status"]!="measured":continue
            self.assertAlmostEqual(ref["net"],got[0],places=9);self.assertEqual(ref["sessions"],got[1])
    def test_no_stop_short_target(self):
        a=w.array("d",[100,101,99,100,0]+[100,104,99,103,0]+[103,106,102,105,1]+[105,105,104,104,0]*30)
        self.assertEqual(w.run_exit(a,.05,None,10)[2],"target")
if __name__=="__main__":unittest.main()
