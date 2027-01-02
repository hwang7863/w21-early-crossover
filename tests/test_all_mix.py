import json,random,unittest
from datetime import date,timedelta
from unittest import mock
from research import exploratory_all_mix as m
K=len(m.CONDS)
def rows(edge,seed,weeks=340,stocks=40,until="9999"):
    """Random flags; stocks with GOLD and CALM earn `edge` more until the given week."""
    rng=random.Random(seed);out=[]
    for w in range(weeks):
        d=date(2020,4,3)+timedelta(days=7*w);wk=[]
        for c in range(stocks):
            f=[rng.random()<.35 for _ in range(K)];hit=f[0] and f[9] and str(d)<until
            r=dict(code=f"c{c}",entry=str(d+timedelta(days=3)),week=str(d),net=rng.gauss(.002+(edge if hit else 0),.10),f=tuple(f))
            m.po.ALT[(r["code"],r["entry"])]=(r["net"],str(d+timedelta(days=17)),False);wk.append(r)
        a=sum(r["net"] for r in wk)/stocks
        for r in wk:r["excess"]=r["net"]-a
        out+=wk
    return out
class T(unittest.TestCase):
    def setUp(self):
        for p in(mock.patch.dict(m.po.ALT,{},clear=True),mock.patch.object(m,"BOOT",300),mock.patch.object(m.one,"RUNS",40),mock.patch.object(m,"flags",lambda r:r["f"])):p.start();self.addCleanup(p.stop)
        m.block_weights.__defaults__=(300,)+m.block_weights.__defaults__[1:]
    def test_planted_rule_is_found_confirmed_and_survives_the_search(self):
        x=m.analyse(rows(.06,1));self.assertEqual(x["combinations"],1470);self.assertEqual(x["frozen"][0]["rule"],"GOLD+CALM");self.assertTrue(x["frozen"][0]["research"]);self.assertLessEqual(x["frozen"][0]["luck_all"],.05);json.dumps(x)
    def test_noise_does_not_survive_the_search(self):
        for s in(2,3):
            x=m.analyse(rows(0,s));self.assertFalse(any(r["usable"] for r in x["frozen"]));self.assertTrue(all(r["luck_all"]>.05 for r in x["frozen"]));self.assertLess(abs(x["rank_correlation"]),.35)
    def test_later_weeks_cannot_change_the_choice(self):
        a=rows(.05,4);b=[dict(r,net=-r["net"],excess=-r["excess"]) if r["week"]>=m.SPLIT[1] else r for r in a]
        x,y=m.analyse(a),m.analyse(b);self.assertEqual([r["rule"] for r in x["frozen"]],[r["rule"] for r in y["frozen"]]);self.assertEqual(x["frozen"][0]["chosen_on"],y["frozen"][0]["chosen_on"]);self.assertFalse(y["frozen"][0]["owner"])
    def test_an_edge_that_died_is_not_confirmed(self):
        x=m.analyse(rows(.06,5,until=m.SPLIT[1]));self.assertEqual(x["frozen"][0]["rule"],"GOLD+CALM");self.assertFalse(x["frozen"][0]["owner"])
class Flags(unittest.TestCase):
    def test_flags_match_the_names(self):
        r=dict(golden=True,w21=False,earn=.5,rebreak_volume=1.5,peers8=0.0,leader=1.0,pop=.5,pullback=.2,weeks_since_peak=2,volatility=.02,slope_20w=0,gap=False,tags={"SHRINK":.01},
            close=1,ma30=2,ma40=2,ma40_4=2,lo52=1,hi52=2,ma10=1,rs=50,high6=2)
        self.assertEqual([n for n,f in zip(m.CONDS,m.flags(r)) if f],["GOLD","VOL","LEAD","SETTLE","CALM","SHRINK"])
if __name__=="__main__":unittest.main()
