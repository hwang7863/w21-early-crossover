import json,unittest
from datetime import date,timedelta
from unittest import mock
from research import exploratory_big_winners as m
D=[x for k in range(460) for x in [date(2023,1,2)+timedelta(days=k)] if x.weekday()<5]
def S(code,f):return [dict(code=code,date=d,open=f(k),high=f(k)*1.01,low=f(k)*.99,close=f(k),turnover=1e9) for k,d in enumerate(D)]
class T(unittest.TestCase):
    def test_quarters(self):
        b=m.bases(D);self.assertEqual(str(b[0][0]),"2023-03-31");self.assertTrue(all(x<y[0] for x,y in b))
    def test_winner_found_and_only_past_used(self):
        q=D.index(date(2024,1,1));up=lambda k:100. if k<q else 100*min(3.5,1.05**(k-q));rows=S("K:000010",up)+S("K:000020",lambda k:100.)
        caps={(c,str(b)):(5000,2e11) for c in("K:000010","K:000020") for b,_ in m.bases(D)}
        with mock.patch.dict(m.CAPS,caps,clear=True):v,br=m.collect(rows,D,{})
        w=[r for r in v if r["q"]==1 and r["base"].startswith("2023-12")];self.assertEqual(sorted(r["peak"]>=2 for r in w),[False,True]);self.assertEqual(br,0)
        a,b=sorted(w,key=lambda r:r["peak"]);self.assertEqual({t:a[t] for t in("r20","r60","vol","burst")},{t:b[t] for t in("r20","r60","vol","burst")});json.dumps(m.summary(v))
    def test_age_and_first_base(self):
        caps={(c,str(b)):(5000,2e11) for c in("K:000010","K:000020") for b,_ in m.bases(D)};new=[x for x in S("K:000020",lambda k:100.) if x["date"]>=D[60]]
        with mock.patch.dict(m.CAPS,caps,clear=True):v,_=m.collect(S("K:000010",lambda k:100.)+new,D,{},date(2023,9,1))
        self.assertEqual(min(r["base"] for r in v),"2023-09-29");a={r["code"]:r["age"] for r in v if r["base"]=="2023-09-29"};self.assertEqual(a["K:000010"],9999);self.assertLess(a["K:000020"],200)
    def test_price_break_dropped(self):
        q=D.index(date(2024,1,10))
        with mock.patch.dict(m.CAPS,{("K:000010","2023-12-29"):(5000,2e11)},clear=True):v,br=m.collect(S("K:000010",lambda k:100. if k<q else 300.),D,{})
        self.assertEqual((v,br),([],1))
    def test_owner_shape(self):
        def f(k):return 100. if k<60 else 100+3*(k-60) if k<80 else 160-1.5*(k-80) if k<100 else 130-.5*(k-100) if k<120 else 120+1.2*(k-120)
        s=S("K:000010",f);t=[m.traits(s,i) for i in range(100,150)];self.assertTrue(any(x["cross"] for x in t));self.assertGreater(t[20]["first_rise"],.5);self.assertGreater(t[15]["given_back"],.3)
if __name__=="__main__":unittest.main()
