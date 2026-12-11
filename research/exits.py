"""Research-only exit simulation. Daily OHLC cannot establish intraday order.
Targets are net of modeled round-trip cost. Conservative stop-first on ambiguous bars.
Entry is next scheduled session open; missing/nontradable bars before exit are unresolved.
"""
from math import isfinite

def simulate(signal, sessions, prices, hold=20, target=None, stop=None, cost=.005, schedule=None):
    """schedule: optional ((from_session, target), ...) lowering the target over time; replaces target."""
    if schedule is not None:
        schedule=tuple(sorted(schedule))
        if not schedule or schedule[0][0]!=1 or any(t<=0 for _,t in schedule):raise ValueError("invalid schedule")
    if hold<1 or not 0<=cost<1 or (target is not None and target<=0) or (stop is not None and not 0<stop<1):
        raise ValueError("invalid assumptions")
    days=[d for d in sorted(set(sessions)) if d>signal["week"]][:hold]
    entry=None
    for i,d in enumerate(days):
        b=prices.get((signal["code"],d))
        if b is None or not b.get("tradable",False):
            return dict(status="unresolved_execution",date=d)
        try: o,h,l,c=[float(b[k]) for k in ("open","high","low","close")]
        except (KeyError,TypeError,ValueError): return dict(status="invalid_price",date=d)
        if not all(isfinite(x) and x>0 for x in (o,h,l,c)) or h<max(o,c) or l>min(o,c):
            return dict(status="invalid_price",date=d)
        if entry is None: entry=o
        if schedule is not None:target=[t for start,t in schedule if start<=i+1][-1]
        tp=entry*(1+target)/(1-cost) if target is not None else None
        sl=entry*(1-stop)/(1-cost) if stop is not None else None
        exit_price=None; reason=None; ambiguous=False
        # Opening gap occurs before intraday range. Entry-day costs can trigger a tight stop.
        if sl is not None and o<=sl: exit_price,reason=o,"stop_gap"
        elif tp is not None and o>=tp: exit_price,reason=o,"target_gap"
        elif sl is not None and l<=sl:
            exit_price,reason=sl,"stop"
            ambiguous=tp is not None and h>=tp
        elif tp is not None and h>=tp: exit_price,reason=tp,"target"
        elif i+1==hold: exit_price,reason=c,"time"
        if exit_price is not None:
            return dict(status="measured",entry_date=days[0],exit_date=d,sessions=i+1,
                entry=entry,exit=exit_price,net=exit_price/entry*(1-cost)-1,
                reason=reason,ambiguous=ambiguous,research_only=True)
    return dict(status="incomplete_horizon")

POLICIES={"T1_time":{}, "T2_target20":{"target":.20}, "T3_target30":{"target":.30},
          "T5_target20_stop10":{"target":.20,"stop":.10},
          "T5_target30_stop10":{"target":.30,"stop":.10}}

def compare_exits(signal,sessions,prices,cost=.005):
    return {k:simulate(signal,sessions,prices,cost=cost,**v) for k,v in POLICIES.items()}
