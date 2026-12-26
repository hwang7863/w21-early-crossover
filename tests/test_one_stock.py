import unittest,random
from datetime import date,timedelta
from research import exploratory_one_stock as m
from research.exploratory_breakout import simulate as base
D=[x for k in range(140) for x in [date(2024,1,1)+timedelta(days=k)] if x.weekday()<5];POS={d:k for k,d in enumerate(D)}
def S(v):return [dict(code="K:1",date=d,open=p,high=p*1.01,low=p*.99,close=p,turnover=1) for d,p in zip(D,v)]
class T(unittest.TestCase):
    def test_full_matches_house_simulation(self):
        r=random.Random(5)
        for _ in range(200):
            p=[100.]
            while len(p)<60:p.append(p[-1]*(1+r.gauss(0,.05)))
            s=S(p)
            for t in m.TARGETS:
                o=base(s,0,s[0]["open"],("weekly",.10),POS,D,target=t);a=m.trade(s,0,POS,D,t)
                self.assertAlmostEqual(a[0],o["net"]);self.assertEqual(a[1],str(s[o["sessions"]]["date"]))
    def test_add(self):
        s=S([100,100,92]+[92]*3+[120]*60);a=m.trade(s,0,POS,D,.2,.6,.4,False)   # adds at the 92 open
        self.assertAlmostEqual(a[0],(.6/100+.4/92)*120*.995-1);self.assertTrue(a[2])
        s=S([100,100,96]+[96]*60);self.assertAlmostEqual(m.trade(s,0,POS,D,.2,.6,.4)[0],.4+.6*.96*.995-1)   # never added
    def test_no_stop_holds(self):
        s=S([100]+[80]*70);self.assertLess(POS[date.fromisoformat(m.trade(s,0,POS,D,.2,.6,.4)[1])],8);self.assertEqual(m.trade(s,0,POS,D,.2,.6,.4,False)[1],str(D[30]))
    def test_account(self):
        by={"a":[(.2,"c",True)],"b":[(-.5,"z",False)],"c":[(-.1,"d",False)],"d":[(-.9,"e",False)]}
        e=m.account(by,sorted(by),random.Random(1));self.assertAlmostEqual(e[0],1.08);self.assertEqual(e[2:],(2,1))
if __name__=="__main__":unittest.main()
