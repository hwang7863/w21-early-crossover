import unittest
from datetime import date,timedelta
from research.exploratory_albatross import sim
def series(bars):
    d0=date(2024,1,1);cal=[d0+timedelta(days=i) for i in range(len(bars))]
    s=[dict(date=d,open=o,high=h,low=l,close=c) for d,(o,h,l,c) in zip(cal,bars)]
    return s,{d:i for i,d in enumerate(cal)},cal
class T(unittest.TestCase):
    def test_half_then_rest(self):
        s,pos,cal=series([(100,101,99,100),(100,100,94,95),(95,95,89,90)]+[(90,90,90,90)]*40)
        r=sim(s,0,100,pos,cal,"alb_stops")
        self.assertEqual(r["parts"],["stop5","stop10"])
        self.assertAlmostEqual(r["net"],.5*(.95*.995-1)+.5*(.90*.995-1))
    def test_half_then_target(self):
        s,pos,cal=series([(100,101,94,100),(100,125,99,121)]+[(120,120,120,120)]*40)
        r=sim(s,0,100,pos,cal,"alb_stops")
        self.assertEqual(r["parts"],["stop5","target"])
    def test_ma5_exit_next_open(self):
        up=[(100+i,101+i,99+i,100+i) for i in range(6)]
        s,pos,cal=series(up+[(105,105,100,101),(102,103,101,102)]+[(102,102,102,102)]*40)
        r=sim(s,0,100,pos,cal,"ma5_only")
        self.assertEqual(r["reason"],"ma5");self.assertEqual(r["sessions"],7)
    def test_base_ignores_daily_dip(self):
        s,pos,cal=series([(100,101,94,100)]+[(100,100,100,100)]*40)
        r=sim(s,0,100,pos,cal,"base");self.assertEqual(r["reason"],"time")
    def test_gap(self):
        s,pos,cal=series([(100,100,100,100),(100,100,100,100),(100,100,100,100)])
        s[2]["date"]=s[2]["date"]+timedelta(days=5)
        self.assertEqual(sim(s,0,100,pos|{s[2]["date"]:9},cal,"base")["status"],"unresolved_gap")
if __name__=="__main__":unittest.main()
