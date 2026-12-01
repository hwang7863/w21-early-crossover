"""Research-only within-sector ranks, measured before and at the signal week.
Input: verified adjusted weekly returns and point-in-time sector membership.
A laggard is a relative rank, not evidence of undervaluation or a buy signal.
"""
from collections import defaultdict
from datetime import timedelta
from math import isfinite,prod
from statistics import mean

def classify(records,asof,min_members=5):
    if min_members<3: raise ValueError("minimum peer count")
    by={}
    for x in records:
        w,c=x["week"],x["code"]
        if w>asof: continue
        if w.weekday()!=4 or (w,c) in by or not x["sector"]: raise ValueError("invalid or duplicate observation")
        if not isfinite(x["ret"]) or x["ret"]<-1: raise ValueError("invalid return")
        by[w,c]=x
    groups=defaultdict(list)
    for (w,c),x in by.items():
        # Prior 3 completed weeks, excluding current signal week.
        old=[by.get((w-timedelta(weeks=i),c)) for i in (1,2,3)]
        if any(a is None or a["sector"]!=x["sector"] for a in old): continue
        prior=prod(1+a["ret"] for a in old)-1
        groups[w,x["sector"]].append((c,prior,x["ret"]))
    result=[]
    for (w,s),members in sorted(groups.items()):
        if len(members)<min_members: continue
        for c,prior,now in sorted(members):
            peers=[(p,n) for cc,p,n in members if cc!=c]
            rank=(sum(p<prior for p,n in peers)+.5*sum(p==prior for p,n in peers))/len(peers)
            relative=now-mean(n for p,n in peers)
            kind="leader" if rank>=.8 else "laggard" if rank<=.2 else "middle"
            result.append(dict(week=w,sector=s,code=c,prior_return=prior,prior_rank=rank,
                current_return=now,current_excess=relative,kind=kind,
                emerging_laggard=kind=="laggard" and now>0 and relative>0,
                members=len(members),research_only=True))
    return result
