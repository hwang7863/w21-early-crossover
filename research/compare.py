"""Preregistered research comparison; not a validated trading strategy.
Inputs are weekly signal records and point-in-time sector features.
Outputs are eligible research signals, not orders or return estimates.
"""
from collections import defaultdict
from math import ceil, isfinite

MODELS=("A_cross","B_early","C_base","D_rs2","E_rs3","F_turnover","S03_breadth","S04_combined","S05_reentry")
def compare(signals, sector_features, membership):
    """membership maps (week,code) to sector known on that date.
    Missing sector information is reported, never interpreted as weak momentum.
    Signal records must carry medium=20 or 21 and fields from weekly.signal.
    """
    groups=defaultdict(list)
    lookup={}
    for s in sector_features:
        key=(s["week"],s["sector"])
        if key in lookup: raise ValueError("duplicate sector feature")
        lookup[key]=s
        groups[s["week"]].append(s)
    cutoff={}
    for w,rows in groups.items():
        for k in ("rs2","rs3"):
            vals=sorted((x[k] for x in rows if isfinite(x[k])),reverse=True)
            if vals: cutoff[w,k]=vals[ceil(len(vals)*.2)-1]
    out=[]; seen=set()
    for x in signals:
        key=(x["week"],x["code"],x["medium"])
        if key in seen: raise ValueError("duplicate signal")
        seen.add(key)
        if x["medium"] not in (20,21): raise ValueError("invalid medium")
        phase=x["phase"]
        early=phase=="pre_cross"
        base=early and x["base_reversal"]
        s=lookup.get((x["week"],membership.get(key[:2])))
        def lead(k):
            if s is None or (x["week"],k) not in cutoff: return None
            return s[k]>0 and s[k]>=cutoff[x["week"],k]
        l2,l3=lead("rs2"),lead("rs3")
        def filt(*v):
            if any(a is False for a in v): return False
            return None if any(a is None for a in v) else True
        turnover=None if s is None or s["turnover_ratio"] is None else s["turnover_ratio"]>=1.5
        breadth=None if s is None else s["breadth"]>=.6
        flags={"A_cross":phase=="cross","B_early":early,"C_base":base,
               "D_rs2":filt(base,l2),"E_rs3":filt(base,l3),
               "F_turnover":filt(base,l3,turnover),
               "S03_breadth":filt(base,l3,breadth),
               "S04_combined":filt(base,l3,turnover,breadth),
               "S05_reentry":filt(base,l3,turnover,breadth,None if s is None else s["phase"]=="reentry")}
        out.append(dict(week=key[0],code=key[1],medium=key[2],flags=flags,
             sector=None if s is None else s["sector"],sector_age=None if s is None else s["age"],research_only=True))
    return out
