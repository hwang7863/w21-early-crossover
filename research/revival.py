"""Sector Revival: preregistered research hypotheses, no performance claims."""
from datetime import timedelta

def revival_features(week, sector, history):
    """history keyed (week,sector), using only observed point-in-time features."""
    now=history.get((week,sector))
    prior=[history.get((week-timedelta(weeks=i),sector)) for i in range(1,5)]
    if now is None or any(x is None for x in prior): return None
    former=any(x["leading"] for x in prior[2:4])
    cooled=any(not x["leading"] for x in prior[:2])
    improving=now["rs3"]>prior[0]["rs3"]
    return dict(former_leader=former,cooled=cooled,improving=improving,
        revived=former and cooled and improving and now["leading"],
        early_revival=former and cooled and improving,
        research_only=True)

def revival_signals(signals, sector_features, membership):
    lookup={}
    for x in sector_features:
        k=x["week"],x["sector"]
        if k in lookup: raise ValueError("duplicate sector snapshot")
        lookup[k]=x
    out=[]
    for x in signals:
        w,c=x["week"],x["code"]
        s=membership.get((w,c))
        f=revival_features(w,s,lookup)
        valid=x["phase"]=="cross" and x["base_reversal"]
        flags={k:False if not valid else None if f is None else f[v]
            for k,v in [("R1_former","former_leader"),("R2_early_revival","early_revival"),("R3_confirmed_revival","revived")]}
        out.append(dict(week=w,code=c,medium=x["medium"],flags=flags,research_only=True))
    return out

def extended_revival_features(week, sector, history, older_weeks=range(5,13)):
    """Separate comparator for philosophy item 5: leaders older than 3-4 weeks may also revive.
    Leaves revival_features unchanged. Uses only weeks <= signal week."""
    now=history.get((week,sector))
    recent=[history.get((week-timedelta(weeks=i),sector)) for i in range(1,5)]
    older=[history.get((week-timedelta(weeks=i),sector)) for i in older_weeks]
    if now is None or any(x is None for x in recent): return None
    known=[x for x in older if x is not None]
    older_leader=any(x["leading"] for x in known) if known else None
    recent_leader=any(x["leading"] for x in recent[2:4])
    cooled=any(not x["leading"] for x in recent[:2])
    improving=now["rs3"]>recent[0]["rs3"]
    only_older=None if older_leader is None else (older_leader and not recent_leader)
    return dict(older_former_leader=only_older,
        older_early_revival=None if only_older is None else (only_older and cooled and improving),
        any_former_early_revival=None if older_leader is None and not recent_leader else ((recent_leader or bool(older_leader)) and cooled and improving),
        research_only=True)
