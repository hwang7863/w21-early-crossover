"""Offline integration of W21 research modules.
Requires verified inputs. Event study only, not portfolio performance or recommendations.
No network, no D1 writes. Holdout results must be separately authorized after freeze.
"""
from collections import defaultdict,Counter
from datetime import date,timedelta
from .ingest import require_adjusted
from .weekly import weekly,signal
from .sector import sector_history
from .compare import compare
from .revival import revival_signals
from .laggards import classify
from .fundamentals import features
from .event_returns import event_return,summary
from .exits import compare_exits, POLICIES
from statistics import mean

PERIODS={"development":(date(2021,12,1),date(2023,12,31)),
         "validation":(date(2024,1,1),date(2024,12,31)),
         "holdout":(date(2025,1,1),date(2026,11,30))}
def conjunction(*values):
    if any(v is False for v in values): return False
    if any(v is None for v in values): return None
    return True

def run(daily,calendar,peer_records,financials,membership,asof,period="development",cost=.005):
    if period not in PERIODS or period=="holdout": raise ValueError("holdout locked pending research freeze")
    start,end=PERIODS[period]
    end=min(end,asof)
    sessions=sorted({d for d in calendar if d<=end})
    rows=list(require_adjusted(x for x in daily if x["date"]<=end))
    peers=[x for x in peer_records if x["week"]<=end]
    financials=list(financials)
    prices={}
    for x in rows:
        key=x["code"],x["date"]
        if key in prices: raise ValueError("duplicate daily price")
        prices[key]=x
    bars=weekly([x for x in rows if x.get("tradable") is True],sessions,end)
    signals=[]
    for code,series in bars.items():
        for i,b in enumerate(series):
            if not start<=b["week"]<=end: continue
            for medium in (20,21):
                s=signal(series[max(0,i-25):i+1],medium)
                if s and s["phase"]!="none": signals.append(dict(code=code,medium=medium,**s))
    sector=sector_history(peers,end)
    lag={(x["week"],x["code"]):x for x in classify(peers,end)}
    comparisons=compare(signals,sector,membership)
    revival=revival_signals(signals,sector,membership)
    outcomes=defaultdict(list); unknown=Counter(); counts=Counter()
    details=[]; policy_results=defaultdict(list)
    for sig,a,b in zip(signals,comparisons,revival):
        w,c,n=sig["week"],sig["code"],sig["medium"]
        if any((z["week"],z["code"],z["medium"])!=(w,c,n) for z in (a,b)): raise ValueError("signal join mismatch")
        flags={**a["flags"],**b["flags"]}
        cross=sig["phase"]=="cross"
        flags["A1_cross_base"]=cross and sig["base_reversal"]
        peer=lag.get((w,c))
        if peer and peer["sector"]!=membership.get((w,c)): raise ValueError("inconsistent sector membership")
        f=features(financials,c,w)
        emerging=None if peer is None else peer["emerging_laggard"]
        leader=None if peer is None else peer["kind"]=="leader"
        profit=f.get("turnaround_qoq")
        flags["L1_cross_leader"]=conjunction(cross,leader)
        flags["L2_cross_emerging"]=conjunction(cross,emerging)
        flags["R4_revival_laggard"]=conjunction(flags["R2_early_revival"],emerging)
        flags["R5_revival_laggard_profit"]=conjunction(flags["R4_revival_laggard"],profit)
        flags["F1_cross_profit"]=conjunction(cross,profit)
        # Factorial research groups: compare each preferred condition and their overlaps.
        bottom=flags["A1_cross_base"]
        revived=flags["R2_early_revival"]
        flags["P1_bottom_profit"]=conjunction(bottom,profit)
        flags["P2_revival_profit"]=conjunction(revived,profit)
        yoy=f.get("turnaround_yoy")
        flags["F2_cross_profit_yoy"]=conjunction(cross,yoy)
        e=event_return(sig,sessions,prices,cost=cost)
        # Avoid cross-boundary outcomes: all policies need full prospective observation.
        exits=compare_exits(sig,sessions,prices,cost=cost) if e["status"]!="incomplete_horizon" else {}
        for name,v in flags.items():
            key=(n,name)
            counts[key]+=1
            if v is None: unknown[key]+=1
            elif v:
                outcomes[key].append(e)
                for policy in POLICIES:
                    policy_results[n,name,policy].append(exits.get(policy,dict(status='incomplete_horizon')))
        details.append(dict(week=w,code=c,medium=n,flags=flags,event=e,exits=exits))
    report=[dict(medium=k[0],model=k[1],evaluated_signals=counts[k],unknown_condition=unknown[k],**summary(outcomes[k])) for k in sorted(counts)]
    policy_report=[]
    for (n,name,policy),events in sorted(policy_results.items()):
        measured=[x for x in events if x['status']=='measured']
        policy_report.append(dict(medium=n,model=name,policy=policy,total=len(events),measured=len(measured),
            unresolved=len(events)-len(measured),mean_return=mean(x['net'] for x in measured) if measured else None,
            win_rate=mean(x['net']>0 for x in measured) if measured else None,
            ambiguous=sum(x['ambiguous'] for x in measured),exit_reasons=dict(Counter(x['reason'] for x in measured))))
    return dict(period=period,asof=end,report=report,policy_report=policy_report,details=details,research_only=True,
                limitations="Repeated and overlapping signals; no portfolio MDD or independent review.")
