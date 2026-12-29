import unittest,random
from datetime import date,timedelta
from research import exploratory_exit_lines as m
from research.exploratory_breakout import simulate as base
D=[x for k in range(140) for x in [date(2024,1,1)+timedelta(days=k)] if x.weekday()<5];POS={d:k for k,d in enumerate(D)}
def B(v):return [dict(code="K:1",date=d,open=o,high=h,low=l,close=c,turnover=1) for d,(o,h,l,c) in zip(D,v)]
def flat(p,n):return [(p,p,p,p)]*n
T=lambda v,p:m.trade(B(v),0,POS,D,p)
class Case(unittest.TestCase):
    def test_house_matches_shared_simulation(self):
        r=random.Random(5)
        for _ in range(300):
            p=[100.]
            while len(p)<60:p.append(p[-1]*(1+r.gauss(0,.05)))
            s=B([(x,x*1.02,x*.98,x) for x in p]);o=base(s,0,s[0]["open"],("weekly",.10),POS,D);a=m.trade(s,0,POS,D,"house")
            self.assertAlmostEqual(a[0],o["net"]);self.assertEqual(a[3],o["sessions"])
            for q in m.POLICIES:self.assertIsNotNone(m.trade(s,0,POS,D,q))
    def test_breakeven_line_starts_next_session(self):
        v=[(100,100,100,100),(100,112,95,110),(108,109,99,101)]+flat(130,40)   # the 95 low on the arming day must not sell
        a=T(v,"be10");self.assertEqual(a[3],2);self.assertAlmostEqual(a[0],.995-1)
        self.assertAlmostEqual(T(v,"house")[0],130*.00995-1)
    def test_gap_below_line_sells_at_open(self):
        v=[(100,100,100,100),(100,112,100,110),(96,97,95,96)]+flat(96,40)
        a=T(v,"be10");self.assertAlmostEqual(a[0],.96*.995-1);self.assertTrue(a[2])
    def test_trail_follows_the_highest_high(self):
        v=[(100,100,100,100),(100,115,100,115),(116,140,115,140),(139,139,120,121)]+flat(121,40)
        self.assertAlmostEqual(T(v,"be10_trail")[0],1.26*.995-1);self.assertAlmostEqual(T(v,"ride20")[0],1.26*.995-1)
        self.assertAlmostEqual(T(v,"half20")[0],.5*1.2+.5*1.26*.995-1)
    def test_ride_has_no_line_before_20(self):
        v=[(100,100,100,100),(100,115,100,115)]+flat(95,40)
        a=T(v,"ride20");self.assertEqual(a[3],30);self.assertAlmostEqual(a[0],.95*.995-1);self.assertEqual(T(v,"half20")[:2],a[:2])
    def test_weekly_stop_stays(self):
        v=flat(100,1)+flat(85,60)
        for q in m.POLICIES:self.assertAlmostEqual(T(v,q)[0],.85*.995-1)
if __name__=="__main__":unittest.main()
