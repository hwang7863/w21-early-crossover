"""PRE-REGISTERED discovery (VALIDATION_PROTOCOL 2026-12-15): let the data find the setup in one window, test it once in
the other. Sample: every liquid common share (20-session turnover >= 3bn), every week; entry next session's open; exit
+20% / weekly -10% / 30 sessions. Excess = net minus the mean net of all samples entering the same day.
Discovery (2020-04..2022-07 signals): 14 point-in-time weekly features cut into quintiles on that window; every single
feature range and every pair of ranges of two features (contiguous quintiles) with n >= 300 is scored by the t-value of
its mean excess; the top 3 by t (no two sharing the same feature pair) are frozen with their cut values.
Holdout (2022-08..2026-11, once): a rule passes if mean net > 0 and mean excess > 0 with week-block bootstrap p < 0.05/3."""
import json,random
from collections import defaultdict
from datetime import datetime,timezone,date
from bisect import bisect_right
from pathlib import Path
from statistics import mean,pstdev
from .exploratory_breakout import simulate
from .exploratory_fair import common_share,features,LIQ
from .signal_fields import pop_settle,weekly_fields

FEATURES=["pop","pullback","above_settle","from_base","weeks_since_peak","rest_depth","tight3","dryup","rebreak_volume",
          "r26","close_vs_20w","close_vs_60w","slope_20w","volatility"]
STOP=("weekly",.10);MIN_N=300;TOP=3;BOOT=2000

def ma(c,k,n):return sum(c[k-n+1:k+1])/n

def week_features(b,i):
    c=[x["close"] for x in b]
    ps=pop_settle(b,i);wf=weekly_fields(b,i)
    if not ps or not wf or i<64:return None
    lo=min(range(i-25,i+1),key=lambda k:b[k]["low"])
    p=max(range(lo,i),key=lambda k:b[k]["high"]) if lo<i else i
    f=dict(ps,rest_depth=wf["rest_depth"],tight3=wf["tight3"],dryup=wf["dryup"],rebreak_volume=wf["rebreak_volume"],
        weeks_since_peak=i-p,r26=c[i]/c[i-26]-1,close_vs_20w=c[i]/ma(c,i,20)-1,close_vs_60w=c[i]/ma(c,i,60)-1,
        slope_20w=ma(c,i,20)/ma(c,i-4,20)-1)
    return f if all(f.get(k) is not None for k in FEATURES if k!="volatility") else None

def sample(rows,calendar,names,first_week,last_week):
    from .weekly import weekly
    pos={d:i for i,d in enumerate(calendar)}
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    for s in by.values():s.sort(key=lambda x:x["date"])
    bars=weekly(rows,calendar,max(calendar));out=[]
    for code,b in bars.items():
        if not common_share(code,names.get(code)):continue
        s=by[code];dix={x["date"]:k for k,x in enumerate(s)}
        for i in range(64,len(b)):
            w=b[i]["week"]
            if not(first_week<=str(w)<=last_week):continue
            if any((b[k]["week"]-b[k-1]["week"]).days!=7 for k in range(i-63,i+1)):continue
            j=bisect_right(calendar,w)
            if j>=len(calendar) or calendar[j] not in dix:continue
            k=dix[calendar[j]];fl=features(s,k)
            if not fl or fl["turn"]<LIQ:continue
            f=week_features(b,i)
            if not f:continue
            o=simulate(s,k,s[k]["open"],STOP,pos,calendar)
            if o["status"]!="measured":continue
            f["volatility"]=fl["vol"]
            out.append(dict(code=code,name=names.get(code),week=str(w),entry=str(calendar[j]),net=o["net"],**f))
    byday=defaultdict(list)
    for r in out:byday[r["entry"]].append(r["net"])
    avg={d:mean(v) for d,v in byday.items()}
    for r in out:r["excess"]=r["net"]-avg[r["entry"]]
    return out

def quintile_cuts(values):
    v=sorted(values);n=len(v);return [v[int(n*q/5)] for q in range(1,5)]

def q_of(x,cuts):return bisect_right(cuts,x)

RANGES=[(a,b) for a in range(5) for b in range(a,5) if (a,b)!=(0,4)]

def describe(rule,cuts):
    parts=[]
    for f,(a,b) in rule:
        lo=None if a==0 else cuts[f][a-1];hi=None if b==4 else cuts[f][b]
        parts.append(dict(feature=f,low=lo,high=hi))
    return parts

def matches(r,rule,cuts):
    return all(a<=q_of(r[f],cuts[f])<=b for f,(a,b) in rule)

def tstat(v):
    if len(v)<2:return 0
    sd=pstdev(v);return mean(v)/(sd/len(v)**.5) if sd else 0

def discover(train,features=None,min_n=None):
    import numpy as np
    FEATURES=features or globals()["FEATURES"];MIN_N=min_n or globals()["MIN_N"]
    cuts={f:quintile_cuts([r[f] for r in train]) for f in FEATURES}
    Q=np.array([[q_of(r[f],cuts[f]) for f in FEATURES] for r in train],dtype=np.int64)
    ex=np.array([r["excess"] for r in train],dtype=float)
    cands=[]
    def add(n,s1,s2,rule):
        if n<MIN_N:return
        m=s1/n;var=s2/n-m*m
        t=m/((var/n)**.5) if var>0 else 0.0
        cands.append((float(t),float(m),int(n),rule))
    F=len(FEATURES)
    for x in range(F):
        n=np.bincount(Q[:,x],minlength=5);s1=np.bincount(Q[:,x],ex,5);s2=np.bincount(Q[:,x],ex*ex,5)
        for a,b in RANGES:add(n[a:b+1].sum(),s1[a:b+1].sum(),s2[a:b+1].sum(),((FEATURES[x],(a,b)),))
    for x in range(F):
        for y in range(x+1,F):
            cell=Q[:,x]*5+Q[:,y]
            n=np.bincount(cell,minlength=25).reshape(5,5);s1=np.bincount(cell,ex,25).reshape(5,5);s2=np.bincount(cell,ex*ex,25).reshape(5,5)
            for a,b in RANGES:
                for c,d in RANGES:
                    add(n[a:b+1,c:d+1].sum(),s1[a:b+1,c:d+1].sum(),s2[a:b+1,c:d+1].sum(),((FEATURES[x],(a,b)),(FEATURES[y],(c,d))))
    cands.sort(key=lambda c:-c[0]);chosen=[];used=set()
    for t,m,n,rule in cands:
        fs=frozenset(f for f,_ in rule)
        if fs in used:continue
        chosen.append(dict(rule=rule,t=t,mean_excess=m,n=n));used.add(fs)
        if len(chosen)==TOP:break
    return cuts,chosen,len(cands)

def block_p(rows,seed=11):
    byw=defaultdict(list)
    for r in rows:byw[r["week"]].append(r["excess"])
    weeks=list(byw);rng=random.Random(seed)
    tot=lambda ws:sum(sum(byw[w]) for w in ws)/max(1,sum(len(byw[w]) for w in ws))
    le=sum(tot([rng.choice(weeks) for _ in weeks])<=0 for _ in range(BOOT))
    return (le+1)/(BOOT+1),len(weeks)

def evaluate(rows,rule,cuts):
    m=[r for r in rows if matches(r,rule,cuts)]
    if not m:return dict(n=0)
    p,weeks=block_p(m)
    years=defaultdict(list)
    for r in m:years[r["entry"][:4]].append(r)
    return dict(n=len(m),weeks=weeks,mean_net=mean(r["net"] for r in m),mean_excess=mean(r["excess"] for r in m),
        hit_rate=sum(r["net"]>0 for r in m)/len(m),p_block=p,
        by_year={y:dict(n=len(v),mean_net=mean(r["net"] for r in v),mean_excess=mean(r["excess"] for r in v)) for y,v in sorted(years.items())},
        recent=[dict(name=r.get("name"),week=r["week"],net=r["net"]) for r in sorted(m,key=lambda r:r["week"])[-5:]])

def main():
    from .unseen_test import window_loader,SIGNAL_END
    from .exploratory_events import load
    a=window_loader()();train=sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END);del a
    cuts,chosen,ncand=discover(train)
    for c in chosen:c["train"]=evaluate(train,c["rule"],cuts)
    base_train=dict(n=len(train),mean_net=mean(r["net"] for r in train))
    del train
    from . import exploratory_events as ev
    from datetime import date as _d
    ev.START,ev.END,ev.LAST=_d(2021,6,1),_d(2026,11,30),_d(2026,11,30)   # undo the discovery loader's window
    b=ev.load();test=sample(b[0],b[1],b[2],"2022-08-01","2026-11-30");del b
    alpha=.05/TOP
    for c in chosen:
        c["holdout"]=h=evaluate(test,c["rule"],cuts)
        c["passes"]=bool(h.get("n") and h["mean_net"]>0 and h["mean_excess"]>0 and h["p_block"]<alpha)
        c["description"]=describe(c["rule"],cuts)
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_discovery_then_holdout",
        candidates_scored=ncand,train_base=base_train,holdout_base=dict(n=len(test),mean_net=mean(r["net"] for r in test)),
        alpha=alpha,quintile_cuts=cuts,rules=chosen,
        warning="Discovery on 2020-22 only; 2022-26 used once. 2022-26 was inspected in earlier studies of other rules. Not a recommendation.")
    Path("research/status/exploratory_discovery_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps([dict(d=c["description"],tr=c["train"]["mean_excess"],ho=c["holdout"],ok=c["passes"]) for c in chosen],ensure_ascii=False,default=str)[:3000])
def holdout_only():
    """Correction (2026-12-15): the first run's holdout loaded only 2022-08..10, because the discovery loader had moved
    exploratory_events' window globals. Re-evaluate the FROZEN rules and cuts from that run on the full holdout."""
    import os
    from . import exploratory_events as ev
    from datetime import date as _d
    path=Path("research/status/exploratory_discovery_adjusted.json");rep=json.loads(path.read_text())
    ev.START,ev.END,ev.LAST=_d(2021,6,1),_d(2026,11,30),_d(2026,11,30)
    b=ev.load();test=sample(b[0],b[1],b[2],"2022-08-01","2026-11-30");del b
    alpha=.05/TOP;cuts=rep["quintile_cuts"]
    for c in rep["rules"]:
        c["holdout_first_run_partial"]=c.pop("holdout");c.pop("passes",None)
        c["holdout"]=h=evaluate(test,c["rule"],cuts)
        c["passes"]=bool(h.get("n") and h["mean_net"]>0 and h["mean_excess"]>0 and h["p_block"]<alpha)
    rep["holdout_base"]=dict(n=len(test),mean_net=mean(r["net"] for r in test),first=min(r["week"] for r in test),last=max(r["week"] for r in test))
    rep["holdout_rerun_utc"]=datetime.now(timezone.utc).isoformat()
    rep["correction"]="First holdout covered only 2022-08..10 (loader bug); rules and cuts unchanged; full holdout re-evaluated once."
    path.write_text(json.dumps(rep,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps([dict(d=c["description"],ho={k:c["holdout"].get(k) for k in ("n","mean_net","mean_excess","p_block")},ok=c["passes"]) for c in rep["rules"]],ensure_ascii=False,default=str))

if __name__=="__main__":
    import sys
    holdout_only() if "--holdout-only" in sys.argv else main()
