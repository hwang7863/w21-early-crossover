import unittest
from datetime import date,timedelta
from research.exploratory_split import simulate_split
from research.exploratory_breakout import simulate

def make(path):
    cal=[];d=date(2024,1,1)
    while len(cal)<len(path):
        if d.weekday()<5:cal.append(d)
        d+=timedelta(days=1)
    s=[dict(date=c,open=o,high=h,low=l,close=cl) for c,(o,h,l,cl) in zip(cal,path)]
    return s,cal,{c:i for i,c in enumerate(cal)}

class TestSplit(unittest.TestCase):
    def test_fixed_matches_existing_rule(self):
        path=[(100,101,99,100)]+[(100+i,102+i,99+i,101+i) for i in range(1,40)]
        s,cal,pos=make(path)
        a=simulate_split(s,0,100,.10,pos,cal,1.0,None,30);b=simulate(s,0,100,("weekly",.10),pos,cal)
        self.assertEqual(a["sessions"],b["sessions"]);self.assertAlmostEqual(a["net"],b["net"])
    def test_half_then_trail(self):
        path=[(100,100,100,100)]*3+[(110,125,110,124),(124,140,123,139),(139,139,120,121)]+[(121,121,120,120)]*40
        s,cal,pos=make(path)
        r=simulate_split(s,0,100,.10,pos,cal,.5,.10,30)
        self.assertEqual(r["reason"],"target_then_trail");self.assertAlmostEqual(r["rest_part"],126*(1-.005)/100-1)
    def test_stop_before_target_whole(self):
        path=[(100,100,100,100)]*2+[(95,95,85,86)]*3+[(86,86,85,85)]*40
        s,cal,pos=make(path)
        r=simulate_split(s,0,100,.10,pos,cal,.5,.10,30);self.assertEqual(r["reason"],"weekly_stop")
if __name__=="__main__":unittest.main()
