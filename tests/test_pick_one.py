import json,random,unittest
from datetime import date,timedelta
from unittest import mock
from research import exploratory_pick_one as m
def R(code,net,**k):return dict(dict(code=code,entry="2023-01-02",week="2022-12-30",net=net,volatility=.02,r26=0,rebreak_volume=1,r4=0,pop=.5,earn=1),**k)
class T(unittest.TestCase):
    def test_directions(self):
        p=[R("a",.1,volatility=.01,r26=.1,rebreak_volume=3,r4=.3,pop=.2,earn=0),R("b",0,volatility=.03,r26=.5,rebreak_volume=1,r4=-.1,pop=.9,earn=2)]
        first={k:m.order(p,k)[0][1][0]["code"] for k in m.RANKS}
        self.assertEqual(first,dict(CALM="a",STRONG="b",VOLUME="a",NOTRUN="b",POP="b",EARN="b",OWNER="b"))
    def test_ties_and_top3(self):
        g=m.order([R("a",.2,earn=2),R("b",0,earn=2),R("c",-.1),R("d",.3)],"EARN");self.assertEqual(len(g[0][1]),2)
        self.assertAlmostEqual(m.top_mean(g,1),.1);self.assertAlmostEqual(m.top_mean(g,3),(.2+.1)/3);self.assertEqual(m.pct([1,1,2]),[.25,.25,1])
    def test_account_skips_while_holding(self):
        rows={d:[R("a",0,entry=d)] for d in("2023-01-02","2023-01-09","2023-01-16")}
        with mock.patch.dict(m.ALT,{("a","2023-01-02"):(.2,"2023-01-10",False),("a","2023-01-09"):(-.5,"2023-01-12",False),("a","2023-01-16"):(-.1,"2023-01-20",False)},clear=True),mock.patch.object(m,"STARTS",1):
            x=m.accounts(sorted(rows),rows);self.assertAlmostEqual(x["median"],1.08);self.assertEqual(x["trades"],2)
    def test_planted_skill_is_found_and_noise_is_not(self):
        rng=random.Random(3);sel=[]
        with mock.patch.dict(m.ALT,{},clear=True),mock.patch.object(m.nr,"BOOT",300),mock.patch.object(m.one,"RUNS",20):
            for w in range(120):
                d=date(2021,1,1)+timedelta(days=7*w)
                for c in range(6):
                    v=rng.random();r=R(f"c{c}",.2*(.03-.02*v)/.03*2-.2+rng.gauss(0,.05),entry=str(d+timedelta(days=3)),week=str(d),volatility=.01+.02*v,r26=rng.random(),r4=rng.random(),pop=rng.random(),rebreak_volume=rng.random(),earn=rng.randrange(3))
                    sel.append(r);m.ALT[(r["code"],r["entry"])]=(r["net"],str(d+timedelta(days=8)),False)
            e=m.evaluate(sel,2.3)
        self.assertGreater(e["CALM"]["skill"],.05);self.assertLess(e["CALM"]["p_block8"],.01);self.assertLess(abs(e["STRONG"]["skill"]),.03);json.dumps(e)
        v=m.verdict(dict(G=e,CG=e),dict(G=e,CG=e));self.assertEqual(len(v),m.JUDGED)
if __name__=="__main__":unittest.main()
