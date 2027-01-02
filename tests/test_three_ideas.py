import json,random,unittest
from datetime import date,timedelta
from unittest import mock
from research import exploratory_three_ideas as m
def Q(y,q,op,rc,av):return dict(code="000001",scope="CFS",year=y,quarter=q,operating_profit=op,receipt=rc+"000001",available_on=av,currency="KRW")
def S(n,close=lambda j:100.,turn=lambda j:1e9,sh=lambda j:1e6):
    d=[];x=date(2023,1,2)
    while len(d)<n:
        if x.weekday()<5:d.append(x)
        x+=timedelta(days=1)
    out=[dict(code="KOSPI:000001",date=y,open=close(j),close=close(j),high=close(j),low=close(j),turnover=turn(j),listed_shares=sh(j)) for j,y in enumerate(d)]
    m.SHARES.clear();m.build_gate(out)
    for x in out:x.pop("listed_shares")  # as unseen_test.window_loader does
    return out
class T(unittest.TestCase):
    def test_report_window_and_versions(self):
        R=[Q(2022,3,10,"20221114","20221115"),Q(2023,3,14,"20231114","20231115")];L=m.report_lookup(R)
        self.assertEqual(L("000001","2023-11-17"),date(2023,11,14));self.assertEqual(L("000001","2023-11-24"),date(2023,11,14));self.assertIsNone(L("000001","2023-12-01"));self.assertIsNone(L("000001","2023-11-10"))
        self.assertIsNone(m.report_lookup([R[0],dict(R[1],operating_profit=12)])("000001","2023-11-17"))
        self.assertIsNotNone(m.report_lookup([dict(R[0],operating_profit=-5),R[1]])("000001","2023-11-17"))
        self.assertIsNone(m.report_lookup(R+[Q(2023,3,99,"20240201","20240202")])("000001","2024-02-02"))  # a correction is not a new report
    def test_ideas(self):
        none=lambda c,w:None
        s=S(140,close=lambda j:100+(j%2),turn=lambda j:3e9 if j%2 else 1e9);self.assertEqual(set(m.tags(s,135,none)),{"ACCUM"})
        self.assertEqual(m.tags(S(140,close=lambda j:100+(j%2)),135,none),{})
        s=S(140,sh=lambda j:1e6 if j<60 else .97e6);self.assertAlmostEqual(m.tags(s,135,none)["SHRINK"],.03);self.assertEqual(m.tags(S(140,sh=lambda j:1e6 if j<60 else .5e6),135,none),{})
        s=S(140,close=lambda j:110 if j>=131 else 100,turn=lambda j:2e9 if j>=130 else 1e9);f=lambda c,w:s[130]["date"]
        self.assertAlmostEqual(m.tags(s,135,f)["REACT"],.1);self.assertNotIn("REACT",m.tags(s,131,f))
    def test_no_look_ahead(self):
        rng=random.Random(4);s=S(160,close=lambda j:100+rng.random()*9,turn=lambda j:1e9*(1+rng.random()),sh=lambda j:1e6-j*100);f=lambda c,w:s[135]["date"];a=m.tags(s,140,f)
        t=[dict(x) for x in s]
        for x in t[140:]:x.update(open=1,close=1,turnover=9e12);m.SHARES[(x["code"],str(x["date"]))]=1
        self.assertEqual(a,m.tags(t,140,f))
    def test_gate_is_wired_through_both_loading_paths(self):
        from research import exploratory_filtered as flt
        x=[dict(code="KOSPI:9",date=date(2023,1,2),open=5000.,high=5000.,low=5000.,close=5000.,turnover=1.,listed_shares=1e8)]
        with mock.patch.object(flt,"build_gate",m.build_gate),mock.patch.object(flt,"GATE",set()):
            m.SHARES.clear();flt.apply_factors(x,[]);self.assertEqual(m.SHARES,{("KOSPI:9","2023-01-02"):1e8});self.assertEqual(len(flt.GATE),1)
    def test_planted_edge_passes_and_noise_fails(self):
        def rows(edge,seed):
            rng=random.Random(seed);out=[]
            for w in range(150):
                d=date(2021,1,1)+timedelta(days=7*w);wk=[]
                for c in range(12):
                    r=dict(code=f"c{c}",name="x",entry=str(d+timedelta(days=3)),week=str(d),net=rng.gauss(edge if c<3 else 0,.05),tags={"REACT":.1} if c<3 else {},golden=c%2==0,volatility=.02)
                    m.po.ALT[(r["code"],r["entry"])]=(r["net"],str(d+timedelta(days=8)),False);wk.append(r)
                a=sum(r["net"] for r in wk)/12
                for r in wk:r["excess"]=r["net"]-a
                out+=wk
            return out
        with mock.patch.dict(m.po.ALT,{},clear=True),mock.patch.object(m.nr,"BOOT",300),mock.patch.object(m.one,"RUNS",20):
            good=m.evaluate(rows(.04,1),3);bad=m.evaluate(rows(-.01,2),3)
        v=m.verdict(good,good);self.assertTrue(v["REACT"]["research"] and v["REACT"]["usable"]);self.assertEqual(v["ACCUM"]["why"],"too few");self.assertFalse(m.verdict(bad,bad)["REACT"]["owner"]);json.dumps(good)
if __name__=="__main__":unittest.main()
