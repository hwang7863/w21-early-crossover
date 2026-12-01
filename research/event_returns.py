"""Research event returns, not a portfolio simulation.
Requires complete point-in-time trading calendar and adjusted daily prices.
20-session holding is the primary one-month proxy. Exit at 20th session close.
Missing/suspended/delisted outcomes are explicitly unresolved, never discarded silently.
"""
from math import isfinite, isclose
from statistics import mean

def event_return(signal, sessions, prices, hold=20, cost=.005):
    if hold<1 or not 0<=cost<1: raise ValueError("invalid assumptions")
    future=[d for d in sorted(set(sessions)) if d>signal["week"]][:hold]
    if len(future)<hold: return dict(status="incomplete_horizon")
    bars=[prices.get((signal["code"],d)) for d in future]
    if any(b is None or not b.get("tradable",False) for b in bars):
        return dict(status="unresolved_execution")
    for b in bars:
        o,h,l,c=[float(b[k]) for k in ("open","high","low","close")]
        if not all(isfinite(x) and x>0 for x in (o,h,l,c)) or h<max(o,c) or l>min(o,c):
            return dict(status="invalid_price")
    entry=float(bars[0]["open"])
    factor=1-cost
    net=float(bars[-1]["close"])/entry*factor-1
    mfe=max(float(b["high"]) for b in bars)/entry*factor-1
    mae=min(float(b["low"]) for b in bars)/entry*factor-1
    # Intraday target touch is not a proven fill.
    return dict(status="measured",entry_date=future[0],exit_date=future[-1],net=net,mfe=mfe,mae=mae,
        hit20=mfe>=.20 or isclose(mfe,.20,rel_tol=0,abs_tol=1e-12),
        hit30=mfe>=.30 or isclose(mfe,.30,rel_tol=0,abs_tol=1e-12))

def summary(events):
    events=list(events)
    measured=[e for e in events if e["status"]=="measured"]
    n=len(measured)
    if not n: return dict(total=len(events),measured=0,unresolved=len(events),research_only=True)
    wins=[e["net"] for e in measured if e["net"]>0]
    losses=[-e["net"] for e in measured if e["net"]<0]
    return dict(total=len(events),measured=n,unresolved=len(events)-n,
        win_rate=len(wins)/n,mean_return=mean(e["net"] for e in measured),
        payoff=mean(wins)/mean(losses) if wins and losses else None,
        hit20=mean(e["hit20"] for e in measured),hit30=mean(e["hit30"] for e in measured),
        research_only=True)
