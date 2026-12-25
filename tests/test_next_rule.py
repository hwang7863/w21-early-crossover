import unittest,random
from datetime import date,timedelta
from research import exploratory_next_rule as nr
W=[str(date(2022,1,7)+timedelta(days=7*k)) for k in range(120)]
class T(unittest.TestCase):
    def test_block_p_direction(self):
        rng=random.Random(1)
        good=[dict(week=w,excess=.02+rng.gauss(0,.05)) for w in W for _ in range(5)]
        bad=[dict(r,excess=-r["excess"]) for r in good]
        self.assertLess(nr.block_p(good),.01);self.assertGreater(nr.block_p(bad),.99)
    def test_block_p_stricter_when_weeks_cluster(self):
        rng=random.Random(4);rows=[]
        for k,w in enumerate(W):
            if k%8==0:m=rng.gauss(.006,.04)
            rows.append(dict(week=w,excess=m))
        self.assertGreater(nr.block_p(rows),nr.block_p(rows,block=1))
    def test_half_years(self):
        self.assertEqual(nr.half_years("2021-07-01","2022-03-01"),[("2021-07-01","2022-01-01"),("2022-01-01","2022-07-01")])
    def test_account_slots_and_books(self):
        r=lambda c,e,x,n:dict(code=c,entry=e,exit=x,net=n)
        a=nr.account([r("a","2022-01-03","2022-01-10",.2),r("a","2022-01-04","2022-01-11",.2),r("b","2022-01-11","2022-01-12",-.1)],lambda r:r["code"])
        self.assertEqual(a["trades"],2);self.assertAlmostEqual(a["final"],1.02*(1-.01))
        many=[r(str(k),"2022-01-03","2022-02-01",.1) for k in range(30)]
        self.assertEqual(nr.account(many,lambda r:r["code"])["trades"],nr.SLOTS)
    def test_rank_uses_past_only(self):
        try:import sklearn
        except ImportError:self.skipTest("sklearn")
        rng=random.Random(2);days=[str(date(2020,4,3)+timedelta(days=7*k)) for k in range(100)]
        def make(flip):
            rng.seed(2);out=[]
            for w in days:
                for c in range(100):
                    f={x:rng.random() for x in nr.FEATS};e=f["rs"]*.1+rng.gauss(0,.05)
                    out.append(dict(f,week=w,code=str(c),excess=-e if flip and w>="2021-05-14" else e))
            return out
        a,b=make(False),make(True)
        nr.rank_model(a);nr.rank_model(b)
        s=lambda v:[(r["week"],r["code"]) for r in v if r.get("top") and r["week"]<"2022-01-01"]
        self.assertTrue(s(a));self.assertEqual(s(a),s(b))
        self.assertGreater(sum(r["rs"] for r in a if r.get("top"))/sum(1 for r in a if r.get("top")),.8)
if __name__=="__main__":unittest.main()
