"""Exploratory stop-loss / take-profit grid on the existing W21 base signals.
Philosophy items 10-14: target 20-30%, exit immediately at target, max ~30 sessions,
stops are researched separately. Signals and entry rules are unchanged; only exits vary.
Raw prices, daily bars (stop-first on ambiguous bars), current-industry sector proxy.
"""
import json
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime,timezone,timedelta
from pathlib import Path
from statistics import mean,median
from .exploratory_events import load,evaluate,END
from .exits import simulate
from .weekly import weekly
from .sector import sector_history
from .revival import revival_features
from .laggards import classify

TARGETS=(.20,.30)
STOPS=(None,.07,.10,.15)
HOLDS=(15,20,30)
PERIODS=(("development","2021-12-01","2023-12-31"),("validation","2024-01-01","2024-12-31"),("holdout_exposed","2025-01-01","2026-11-30"))

def period_of(week):
    for name,a,b in PERIODS:
        if a<=str(week)<=b:return name
    return "outside_research_window"

def policy_name(target,stop,hold):
    return f"t{round(target*100)}_{'nostop' if stop is None else 's'+str(round(stop*100))}_h{hold}"

def policies():
    return [(policy_name(t,s,h),t,s,h) for t in TARGETS for s in STOPS for h in HOLDS]

def run_policies(signal,calendar,prices,cost=.005):
    """Pass only the sessions after the signal week; simulate() keeps its own checks."""
    i=bisect_right(calendar,signal["week"])
    window=calendar[i:i+max(HOLDS)]
    return {name:simulate(signal,window,prices,hold=h,target=t,stop=s,cost=cost) for name,t,s,h in policies()}

def metrics(outcomes):
    measured=[e for e in outcomes if e["status"]=="measured"]
    if not measured:return dict(measured=0,unresolved=len(outcomes))
    nets=[e["net"] for e in measured]
    wins=[x for x in nets if x>0];losses=[-x for x in nets if x<0]
    sessions=mean(e["sessions"] for e in measured)
    return dict(measured=len(measured),unresolved=len(outcomes)-len(measured),
        mean_return=mean(nets),median_return=median(nets),win_rate=len(wins)/len(nets),
        payoff=mean(wins)/mean(losses) if wins and losses else None,
        target_rate=mean(e["reason"] in ("target","target_gap") for e in measured),
        stop_rate=mean(e["reason"] in ("stop","stop_gap","weekly_stop") for e in measured),
        stop_gap_rate=mean(e["reason"]=="stop_gap" for e in measured),
        mean_sessions=sessions,return_per_session=mean(nets)/sessions,
        worst_return=min(nets),ambiguous=sum(e["ambiguous"] for e in measured))

def sector_flags(rows,calendar,asof,membership):
    records=[]
    for code,bars in weekly(rows,calendar,asof).items():
        m=membership.get(code)
        if not m:continue
        for a,b in zip(bars,bars[1:]):
            if b["week"]-a["week"]==timedelta(days=7):
                records.append(dict(week=b["week"],code=code,sector=m["industry_code"],ret=b["close"]/a["close"]-1,turnover=b["turnover"]))
    lookup={(x["week"],x["sector"]):x for x in sector_history(records,asof)}
    peers={(x["week"],x["code"]):x for x in classify(records,asof)}
    def flag(code,week):
        m=membership.get(code)
        f=revival_features(week,m["industry_code"],lookup) if m else None
        p=peers.get((week,code))
        return None if not f or not p else bool(f["early_revival"] and p["emerging_laggard"])
    return flag

def summarize(signals,names):
    out=[]
    groups=defaultdict(list)
    for d in signals:
        cohorts=["all_base","no_detected_flags" if not d["flags"] else None,
                 {True:"revival_laggard",False:"not_revival_laggard",None:"sector_unknown"}[d["revival_laggard"]]]
        for c in filter(None,cohorts):
            for period in ("all_periods",period_of(d["week"])):
                groups[d["medium"],c,period].append(d)
    for (medium,cohort,period),ds in sorted(groups.items()):
        # Common set: events measured under every policy, so policies are compared on identical signals.
        common=[d for d in ds if all(d["outcomes"][n]["status"]=="measured" for n in names)]
        out.append(dict(medium=medium,cohort=cohort,period=period,signals=len(ds),comparable=len(common),
            unique_stocks=len({d["code"] for d in ds}),
            policies={n:metrics([d["outcomes"][n] for d in common]) for n in names}))
    return out

def main():
    folder=Path("research/status")
    mapping=json.loads((folder/"industry_mapping.json").read_text())
    rows,calendar,names,quality,unpaired=load()
    asof=min(END,max(calendar))
    prices={(x["code"],x["date"]):x for x in rows}
    _,details,_,_,_=evaluate(rows,calendar,names)
    flag=sector_flags(rows,calendar,asof,mapping["membership"])
    signals=[]
    for d in details:
        if d["phase"]!="cross" or not d["base"]:continue
        signals.append(dict(code=d["code"],week=d["week"],medium=d["medium"],flags=d["flags"],
            revival_laggard=flag(d["code"],d["week"]),outcomes=run_policies(dict(code=d["code"],week=d["week"]),calendar,prices)))
    pnames=[p[0] for p in policies()]
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",
        observed_sessions=len(calendar),observed_calendar_start=str(calendar[0]),observed_calendar_end=str(calendar[-1]),
        unpaired_dates=[str(x) for x in unpaired],signal_count=len(signals),
        policy_grid=dict(targets=TARGETS,stops=STOPS,max_sessions=HOLDS,cost=.005,names=pnames),
        periods=PERIODS,groups=summarize(signals,pnames),
        adjusted_prices_verified=False,calendar_verified=False,sector_verified=False,earnings_verified=False,holdout_exposed=True,
        warning="Signals unchanged (cross + base reversal, SMA5 vs 20/21). Exits use daily raw OHLC: stop assumed first when stop and target touch the same bar, opening gaps fill at the open. Events overlap and are dependent; no capital allocation. Sector cohort uses current industries retrospectively. Exploratory only, no recommendations.")
    from .price_adjustment import price_basis
    report["price_basis"]=price_basis()
    (folder/("exploratory_exits_adjusted.json" if price_basis()=="adjusted" else "exploratory_exits.json")).write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")

if __name__=="__main__":main()
