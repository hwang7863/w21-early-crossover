"""DESCRIPTIVE practicality check (VALIDATION_PROTOCOL 2026-12-25), no pass/fail and no rule is chosen from it.
exploratory_next_rule found CG (calm trend + golden cross week) good per trade but flat as a 10-slot account. Two questions, for
C, CG, HW520, TT_BO with unchanged rules, exits and price rule:
 1. The live signal is often seen only on Monday evening (Friday's prices arrive late). What if the entry is the open ONE SESSION
    LATER? late_excess = late net minus the mean late net of all samples of the same week.
 2. A 10-slot account cannot buy every signal. How much depends on which ones? 500 random buying orders of the rule's OWN
    signals: 5th / 50th / 95th percentile of the final account, and the share ending above 1; next to 500 accounts buying the
    same number of random sample stocks on the same days. Also with a 1.0% instead of 0.5% round-trip cost (net - 0.5%p)."""
import json,random
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_known_algos as ka
from . import exploratory_next_rule as nr

GROUPS=("C","CG","HW520","TT_BO");ORDERS=500;LATE={}

def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=nr.simulate(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured" and k+1<len(s) and pos.get(s[k+1]["date"])==pos.get(s[k]["date"],-9)+1:
        q=nr._sim(s,k+1,s[k+1]["open"],stop,pos,calendar,**kw)
        if q["status"]=="measured":LATE[(s[k]["code"],str(s[k]["date"]))]=(q["net"],str(s[k+1]["date"]),str(s[k+1+q["sessions"]]["date"]))
    return o

def spread(sig,pool=None,seed=31):
    rng=random.Random(seed);fin=[];days=defaultdict(int);byday=defaultdict(list)
    for r in sig:days[r["entry"]]+=1
    for r in pool or ():
        if r["entry"] in days:byday[r["entry"]].append(r)
    for _ in range(ORDERS):
        rows=sig if pool is None else [r for d,n in days.items() for r in rng.sample(byday[d],min(n,len(byday[d])))]
        o={id(r):rng.random() for r in rows};fin.append(nr.account(rows,lambda r:o[id(r)])["final"])
    fin.sort();q=lambda p:fin[int(p*(len(fin)-1))]
    return dict(p5=q(.05),median=q(.5),p95=q(.95),above_1=sum(x>1 for x in fin)/len(fin))

def describe(sig,pool):
    if not sig:return dict(n=0)
    late=[r for r in sig if "late" in r];lr=[dict(r,net=r["late"],entry=r["late_entry"],exit=r["late_exit"]) for r in late]
    return dict(n=len(sig),mean_net=mean(r["net"] for r in sig),mean_excess=mean(r["excess"] for r in sig),late_n=len(late),
        late_net=mean(r["late"] for r in late),late_excess=mean(r["late_excess"] for r in late),late_p_block8=nr.block_p(late,"late_excess"),
        account=spread(sig),account_late=spread(lr),account_cost1=spread([dict(r,net=r["net"]-.005) for r in sig]),random_stocks=spread(sig,pool),
        late_by_year={y:dict(n=len(v),net=mean(v)) for y,v in sorted(_years(late).items())})
def _years(rows):
    d=defaultdict(list)
    for r in rows:d[r["entry"][:4]].append(r["late"])
    return d

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=nr.week_features;dsc.simulate=simulate
    a=window_loader()();s1=flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END);del a
    flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();s2=flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30");del b
    res={}
    for per,rs in (("2020-22",s1),("2022-26",s2)):
        ka.add_rs(rs);byw=defaultdict(list)
        for r in rs:
            r["exit"]=nr.SESSIONS[(r["code"],r["entry"])];q=LATE.get((r["code"],r["entry"]))
            if q:r["late"],r["late_entry"],r["late_exit"]=q;byw[r["week"]].append(r["late"])
        avg={w:mean(v) for w,v in byw.items()}
        for r in rs:
            if "late" in r:r["late_excess"]=r["late"]-avg[r["week"]]
        res[per]={g:describe([r for r in rs if nr.match(g,r)],rs) for g in GROUPS}
    Path("research/status/exploratory_practical.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="descriptive",results=res,warning="Descriptive. Same exposed periods as exploratory_next_rule. Not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    for p,v in res.items():
        for g,x in v.items():print(p,g,json.dumps(x))
if __name__=="__main__":main()
