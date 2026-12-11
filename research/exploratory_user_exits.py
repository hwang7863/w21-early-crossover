"""Owner-requested exit comparison and a signal-time condition scan (exploratory, separate from the frozen grid).

Exits (signals and entry unchanged; max 30 sessions; 0.5% round-trip cost; stop-first on ambiguous bars):
  fixed targets 5/10/15/20% with no stop or a 3% stop, the reference t20_nostop_h30, and step-down
  targets 20% -> 15% after session 10 -> 10% after session 15 -> 5% after session 20 (with/without 3% stop).
Condition scan: features known at the signal week, buckets cut on development-period quintiles only,
ranked on development data; validation (2024) and exposed holdout (2025-26) are reported, never used to rank.
"""
import json
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime,timezone
from itertools import combinations
from pathlib import Path
from statistics import mean
from .exploratory_events import load,evaluate,END
from .exploratory_exits import sector_flags,period_of,metrics
from .exits import simulate

HOLD=30
STEP=((1,.20),(11,.15),(16,.10),(21,.05))
def policies():
    out=[("t20_nostop_h30",dict(target=.20))]
    for t in (.05,.10,.15,.20):
        out.append((f"t{round(t*100)}_s3_h30",dict(target=t,stop=.03)))
        if t!=.20:out.append((f"t{round(t*100)}_nostop_h30",dict(target=t)))
    out+=[("step20_15_10_5_nostop_h30",dict(schedule=STEP)),("step20_15_10_5_s3_h30",dict(schedule=STEP,stop=.03))]
    return out

def run(signal,calendar,prices):
    i=bisect_right(calendar,signal["week"]);window=calendar[i:i+HOLD]
    return {n:simulate(signal,window,prices,hold=HOLD,cost=.005,**kw) for n,kw in policies()}

def features(d,flag):
    m=d.get("market_context") or {}
    return dict(drawdown=d.get("drawdown"),rebound=d.get("rebound"),turnover_ratio=d.get("turnover_ratio"),
        sma_gap=(d["sma5"]/d["sma_medium"]-1) if d.get("sma5") and d.get("sma_medium") else None,
        market_return4=m.get("return4"),market_breadth=m.get("breadth"),
        market=d["code"].split(":")[0],medium=d["medium"],revival_laggard=flag)

NUMERIC=("drawdown","rebound","turnover_ratio","sma_gap","market_return4","market_breadth")
CATEGORICAL=("market","medium","revival_laggard")

def cuts(values,k=5):
    v=sorted(x for x in values if x is not None)
    return [v[int(len(v)*j/k)] for j in range(1,k)] if len(v)>=k*20 else None

def bucket(x,c):
    if x is None:return None
    return "q"+str(1+bisect_right(c,x))

def scan(events,policy,min_dev=150):
    dev=[e for e in events if e["period"]=="development"]
    edges={f:cuts([e["features"][f] for e in dev]) for f in NUMERIC}
    def label(e,f):
        return bucket(e["features"][f],edges[f]) if f in NUMERIC else (None if e["features"][f] is None else str(e["features"][f]))
    feats=[f for f in NUMERIC if edges[f]]+list(CATEGORICAL)
    keys=[(f,) for f in feats]+list(combinations(feats,2))
    cells=defaultdict(lambda:defaultdict(list))
    for e in events:
        o=e["outcomes"][policy]
        if o["status"]!="measured":continue
        for key in keys:
            labels=tuple(label(e,f) for f in key)
            if None in labels:continue
            cells[key,labels][e["period"]].append(o)
    rows=[]
    for (key,labels),by in cells.items():
        if len(by["development"])<min_dev:continue
        row=dict(condition=" & ".join(f"{f}={l}" for f,l in zip(key,labels)))
        for p in ("development","validation","holdout_exposed"):
            ms=metrics(by[p]) if by[p] else dict(measured=0)
            row[p]={k:ms.get(k) for k in ("measured","target_rate","stop_rate","win_rate","mean_return")}
        rows.append(row)
    rows.sort(key=lambda r:-r["development"]["mean_return"])
    base={p:metrics([e["outcomes"][policy] for e in events if e["period"]==p and e["outcomes"][policy]["status"]=="measured"]) for p in ("development","validation","holdout_exposed")}
    return dict(policy=policy,tested_conditions=len(rows),min_development_events=min_dev,
        quintile_edges_development={f:edges[f] for f in NUMERIC},baseline={p:{k:base[p].get(k) for k in ("measured","target_rate","win_rate","mean_return")} for p in base},
        top_by_development_mean=rows[:15],bottom_by_development_mean=rows[-5:],
        validation_positive_share_of_top15=mean((r["validation"]["mean_return"] or 0)>0 for r in rows[:15]) if rows else None)

def main():
    folder=Path("research/status")
    mapping=json.loads((folder/"industry_mapping.json").read_text())
    rows,calendar,names,quality,unpaired=load()
    asof=min(END,max(calendar))
    prices={(x["code"],x["date"]):x for x in rows}
    _,details,_,_,_=evaluate(rows,calendar,names)
    flag=sector_flags(rows,calendar,asof,mapping["membership"])
    events=[]
    for d in details:
        if d["phase"]!="cross" or not d["base"]:continue
        f=flag(d["code"],d["week"])
        events.append(dict(week=d["week"],period=period_of(d["week"]),medium=d["medium"],clean=not d["flags"],
            revival_laggard=f,features=features(d,f),outcomes=run(dict(code=d["code"],week=d["week"]),calendar,prices)))
    names_=[n for n,_ in policies()]
    exits=[]
    for medium in (20,21):
        for cohort,keep in (("all_base",lambda e:True),("revival_laggard",lambda e:e["revival_laggard"] is True)):
            for period in ("all_periods","development","validation","holdout_exposed"):
                ds=[e for e in events if e["medium"]==medium and keep(e) and (period=="all_periods" or e["period"]==period)]
                common=[e for e in ds if all(e["outcomes"][n]["status"]=="measured" for n in names_)]
                exits.append(dict(medium=medium,cohort=cohort,period=period,signals=len(ds),comparable=len(common),
                    policies={n:metrics([e["outcomes"][n] for e in common]) for n in names_}))
    from .price_adjustment import price_basis
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",requested_by="owner",
        price_basis=price_basis(),observed_calendar_start=str(calendar[0]),observed_calendar_end=str(calendar[-1]),
        signal_count=len(events),policies=dict(policies()),exits=exits,
        condition_scan={p:scan([e for e in events if e["medium"]==21],p) for p in ("t10_s3_h30","t20_nostop_h30","step20_15_10_5_s3_h30")},
        holdout_exposed=True,earnings_verified=False,sector_verified=False,
        warning="Owner-requested exit variants compared separately; the frozen grid is unchanged. Conditions are ranked on development data only, with many comparisons (multiple-testing risk); validation and exposed-holdout figures are descriptive. Events overlap; no capital allocation. Exploratory only, no recommendations.")
    out=folder/("exploratory_user_exits_adjusted.json" if price_basis()=="adjusted" else "exploratory_user_exits.json")
    out.write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print("written",out,len(events))
if __name__=="__main__":main()
