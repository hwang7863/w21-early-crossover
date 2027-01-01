import json,random,unittest
from datetime import date,timedelta
from unittest import mock
from research import exploratory_profit_gap as m
def Q(y,q,op,av,rc="1"):return dict(code="000001",scope="CFS",year=y,quarter=q,operating_profit=op,available_on=av,receipt=rc,currency="KRW")
BASE=[Q(2023,q,10,f"2023{q*3+2:02d}15" if q<4 else "20240320") for q in(1,2,3,4)]+[Q(2024,q,20,f"2024{q*3+2:02d}15") for q in(1,2,3)]+[Q(2024,4,20,"20250320")]
class T(unittest.TestCase):
    def test_ttm_uses_only_what_was_known(self):
        look=m.ttm_lookup(BASE);self.assertIsNone(look("000001","2025-03-14"))  # only seven quarters known
        f=look("000001","2025-03-21");self.assertEqual((f["ttm"],f["ttm0"],f["q"],f["q0"]),(80,40,20,10))
        late=m.ttm_lookup(BASE+[Q(2024,4,999,"20250601","2")]);self.assertEqual(late("000001","2025-03-21")["ttm"],80)
        self.assertEqual(late("000001","2025-06-06")["ttm"],1059);self.assertIsNone(look("000001","2025-12-26"))  # stale
    def test_gap_definition(self):
        f=dict(ttm=80,ttm0=40,q=20,q0=10);t=lambda f=f,cap=500,**k:m.tag(dict(dict(name="가나전자",r52=.1),**k),f,cap)
        self.assertTrue(t()["gap"]);self.assertFalse(t(r52=.6)["gap"]);self.assertFalse(t(cap=900)["gap"]);self.assertFalse(t(f=dict(f,q=9))["gap"])
        self.assertFalse(t(name="가나금융지주")["valid"]);self.assertFalse(t(f=dict(f,ttm0=-5))["valid"]);self.assertFalse(t(f=None)["valid"]);self.assertFalse(t(cap=None)["valid"])
        self.assertFalse(t(f=dict(f,ttm=44))["gap"])
    def test_planted_gap_passes_and_noise_fails(self):
        def rows(edge,seed):
            rng=random.Random(seed);out=[]
            for w in range(150):
                d=date(2021,1,1)+timedelta(days=7*w);wk=[]
                for c in range(12):
                    gap=c<3;r=dict(code=f"c{c}",name="x",entry=str(d+timedelta(days=3)),week=str(d),net=rng.gauss(edge if gap else 0,.05),valid=True,gap=gap,lag=rng.random(),golden=c%2==0,volatility=.02,slope_20w=1)
                    m.po.ALT[(r["code"],r["entry"])]=(r["net"],str(d+timedelta(days=8)),False);wk.append(r)
                a=sum(r["net"] for r in wk)/12
                for r in wk:r["excess"]=r["net"]-a
                out+=wk
            return out
        with mock.patch.dict(m.po.ALT,{},clear=True),mock.patch.object(m.nr,"BOOT",300),mock.patch.object(m.one,"RUNS",20):
            good=m.evaluate(rows(.04,1),3);bad=m.evaluate(rows(-.01,2),3)
        v=m.verdict(good,good);self.assertTrue(v["GAP"]["research"] and v["GAP"]["usable"]);self.assertFalse(m.verdict(bad,bad)["GAP"]["owner"]);json.dumps(good)
if __name__=="__main__":unittest.main()
