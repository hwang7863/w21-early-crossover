"""DESCRIPTIVE (VALIDATION_PROTOCOL 2026-12-26 rotation), no pass/fail. Owner: sell at 15-20%, move to the next recommended stock without
waiting out 30 days, "나는 한 종목만 살 거거든". 2,000 random histories of an account that holds 1 (also 2, 3, 5) stocks at a time: when a slot
is free, one signal of the next signal day after the exit date is bought at random (the owner's own choice is not modelled) with 1/slots of
booked equity. Weekly -10% stop, 30-session limit, 0.5% cost. ALL = any stock of the sample, the no-skill comparison.
Reported: trades per year, final multiple (5/50/95%), share above 1, worst fall from a peak of booked equity, longest losing run."""
import json,os,random
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
from . import exploratory_known_algos as ka
from . import exploratory_next_rule as nr
from . import exploratory_target as tg

GROUPS=("CG","HW520","TT_BO","ALL");SLOTS=(1,2,3,5);TS=(.15,.20);RUNS=2000

def history(byday,days,slots,rng):
    eq=peak=1.0;dd=0.;n=run=worst=0;hold=[]
    for d in days:
        for h in sorted(x for x in hold if x[0]<d):
            hold.remove(h);eq+=h[2]*h[1];n+=1;run=run+1 if h[1]<=0 else 0;worst=max(worst,run);peak=max(peak,eq);dd=max(dd,1-eq/peak)
        free=slots-len(hold)
        if free<=0:continue
        c=[r for r in byday[d] if all(r[2]!=h[3] for h in hold)]
        for r in rng.sample(c,min(free,len(c))):hold.append((r[0],r[1],eq/slots,r[2]))
    for h in sorted(hold):eq+=h[2]*h[1];n+=1;run=run+1 if h[1]<=0 else 0;worst=max(worst,run);peak=max(peak,eq);dd=max(dd,1-eq/peak)
    return eq,dd,n,worst

def summarize(rows,t,slots,years,seed=41,runs=RUNS):
    byday=defaultdict(list)
    for code,entry,alt in rows:
        if t in alt:byday[entry].append((alt[t][1],alt[t][0],code))
    days=sorted(byday);rng=random.Random(seed);hs=[history(byday,days,slots,rng) for _ in range(runs)]
    q=lambda i,p:sorted(h[i] for h in hs)[int(p*(runs-1))]
    return dict(signals=sum(map(len,byday.values())),signal_days=len(days),trades_per_year=q(2,.5)/years,p5=q(0,.05),median=q(0,.5),p95=q(0,.95),
        above_1=sum(h[0]>1 for h in hs)/runs,above_2=sum(h[0]>=2 for h in hs)/runs,below_half=sum(h[0]<=.5 for h in hs)/runs,
        drawdown_median=q(1,.5),drawdown_p95=q(1,.95),losing_run_median=q(3,.5),losing_run_p95=q(3,.95))

def save(per,rs):
    from datetime import date
    ka.add_rs(rs);e=sorted(r["entry"] for r in rs);years=(date.fromisoformat(e[-1])-date.fromisoformat(e[0])).days/365.25;res={}
    for g in GROUPS:
        rows=[(r["code"],r["entry"],tg.ALT[(r["code"],r["entry"])]) for r in rs if g=="ALL" or nr.match(g,r)]
        res[g]={f"t{int(t*100)}_slots{k}":summarize(rows,t,k,years) for t in TS for k in SLOTS} if rows else {}
    Path(f"research/status/exploratory_rotation_{per}.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="descriptive",
        requested_by="owner",period=per,years=years,results=res,warning="Descriptive, exposed period, random choice among signals. Not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    print(per,json.dumps(res))

def main():
    tg.save=save;tg.main()
if __name__=="__main__":main()
