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
    out=[("t20_nostop_h30",dict(target=.20)),("t20_s5_h30",dict(target=.20,stop=.05)),("t25_s5_h30",dict(target=.25,stop=.05)),("t30_s5_h30",dict(target=.30,stop=.05))]
    for t in (.05,.10,.15,.20):
        out.append((f"t{round(t*100)}_s3_h30",dict(target=t,stop=.03)))
        if t!=.20:out.append((f"t{round(t*100)}_nostop_h30",dict(target=t)))
    out+=[("step20_15_10_5_nostop_h30",dict(schedule=STEP)),("step20_15_10_5_s3_h30",dict(schedule=STEP,stop=.03))]
    return out

WEEKLY=(("t20_wma_h30",dict(target=.20,rule="ma")),("t20_w7_h30",dict(target=.20,rule=.07)),
        ("t20_w10_h30",dict(target=.20,rule=.10)),("t20_wma_or_w10_h30",dict(target=.20,rule=("ma",.10))))

def weekly_closes(rows,calendar,asof):
    """{(code, week): (close, sma20, sma21)} from complete weeks only, using closes up to that week."""
    from .weekly import weekly
    out={}
    for code,bars in weekly(rows,calendar,asof).items():
        closes=[b["close"] for b in bars]
        for i,b in enumerate(bars):
            sma=lambda n:sum(closes[i-n+1:i+1])/n if i>=n-1 and (b["week"]-bars[i-n+1]["week"]).days==7*(n-1) else None
            out[code,b["week"]]=(b["close"],sma(20),sma(21))
    return out

def simulate_weekly(signal,calendar,prices,wk,medium,target=.20,rule="ma",hold=HOLD,cost=.005):
    """Intraday +target exits immediately; the stop is judged only on the weekly close (last session
    of each week) and executed at the next session's open. Missing bars or weeks -> unresolved."""
    from .weekly import week_end
    i0=bisect_right(calendar,signal["week"]);days=calendar[i0:i0+hold]
    if len(days)<hold:return dict(status="incomplete_horizon")
    rules=rule if isinstance(rule,tuple) else (rule,)
    entry=None;pending=False
    for i,d in enumerate(days):
        b=prices.get((signal["code"],d))
        if b is None or not b.get("tradable",False):return dict(status="unresolved_execution",date=d)
        o,h,l,c=(float(b[k]) for k in ("open","high","low","close"))
        if entry is None:entry=o
        tp=entry*(1+target)/(1-cost)
        def done(price,reason):
            return dict(status="measured",entry_date=days[0],exit_date=d,sessions=i+1,entry=entry,exit=price,
                net=price/entry*(1-cost)-1,reason=reason,ambiguous=False,research_only=True)
        if pending:return done(o,"target_gap" if o>=tp else "weekly_stop")
        if o>=tp:return done(o,"target_gap")
        if h>=tp:return done(tp,"target")
        if i+1==hold:return done(c,"time")
        nxt=calendar[i0+i+1] if i0+i+1<len(calendar) else None
        if nxt is None or week_end(nxt)!=week_end(d):
            w=wk.get((signal["code"],week_end(d)))
            if w is None:return dict(status="unresolved_week",date=d)
            close,s20,s21=w;sma=s20 if medium==20 else s21
            for r in rules:
                if r=="ma" and sma is not None and close<sma:pending=True
                if r!="ma" and close<=entry*(1-r):pending=True
    return dict(status="incomplete_horizon")

def run(signal,calendar,prices,wk=None,medium=21):
    i=bisect_right(calendar,signal["week"]);window=calendar[i:i+HOLD]
    out={n:simulate(signal,window,prices,hold=HOLD,cost=.005,**kw) for n,kw in policies()}
    if wk is not None:
        for n,kw in WEEKLY:out[n]=simulate_weekly(signal,calendar,prices,wk,medium,**kw)
    return out

def index_trend(rows,calendar,cap=.30):
    """Equal-weight daily index proxy per market (KOSPI/KOSDAQ), from consecutive-session closes only.
    Daily stock returns are clipped to the +-30% price limit to blunt residual corporate-action errors.
    Returns {market: (sessions, levels)}; values at a session use data up to that session only."""
    pos={d:i for i,d in enumerate(calendar)}
    by=defaultdict(dict)
    for x in rows:by[x["code"]][x["date"]]=x["close"]
    sums=defaultdict(lambda:defaultdict(lambda:[0.0,0]))
    for code,series in by.items():
        market=code.split(":")[0]
        for d,c in series.items():
            i=pos.get(d)
            if not i:continue
            prev=series.get(calendar[i-1])
            if prev:
                r=max(-cap,min(cap,c/prev-1));cell=sums[market][d];cell[0]+=r;cell[1]+=1
    out={}
    for market,cells in sums.items():
        level=1.0;days=[];levels=[]
        for d in calendar:
            if d in cells and cells[d][1]>=100:level*=1+cells[d][0]/cells[d][1]
            days.append(d);levels.append(level)
        out[market]=(days,levels)
    return out

def trend_at(trend,market,week):
    if market not in trend:return dict(index_above_ma20=None,index_above_ma100=None)
    days,levels=trend[market];i=bisect_right(days,week)-1
    def above(n):return None if i<n-1 else levels[i]>sum(levels[i-n+1:i+1])/n
    return dict(index_above_ma20=above(20),index_above_ma100=above(100))

def features(d,flag,trend=None):
    m=d.get("market_context") or {}
    return dict(drawdown=d.get("drawdown"),rebound=d.get("rebound"),turnover_ratio=d.get("turnover_ratio"),
        sma_gap=(d["sma5"]/d["sma_medium"]-1) if d.get("sma5") and d.get("sma_medium") else None,
        market_return4=m.get("return4"),market_breadth=m.get("breadth"),
        market=d["code"].split(":")[0],medium=d["medium"],revival_laggard=flag,
        **(trend_at(trend,d["code"].split(":")[0],d["week"]) if trend else {}))

NUMERIC=("drawdown","rebound","turnover_ratio","sma_gap","market_return4","market_breadth")
CATEGORICAL=("market","medium","revival_laggard","index_above_ma20","index_above_ma100")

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
        return bucket(e["features"][f],edges[f]) if f in NUMERIC else (None if e["features"].get(f) is None else str(e["features"][f]))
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
    trend=index_trend(rows,calendar)
    wk=weekly_closes(rows,calendar,asof)
    events=[]
    for d in details:
        if d["phase"]!="cross" or not d["base"]:continue
        f=flag(d["code"],d["week"])
        events.append(dict(week=d["week"],period=period_of(d["week"]),medium=d["medium"],clean=not d["flags"],
            revival_laggard=f,features=features(d,f,trend),outcomes=run(dict(code=d["code"],week=d["week"]),calendar,prices,wk,d["medium"])))
    names_=[n for n,_ in policies()]+[n for n,_ in WEEKLY]
    exits=[]
    for medium in (20,21):
        for cohort,keep in (("all_base",lambda e:True),("revival_laggard",lambda e:e["revival_laggard"] is True)):
            for period in ("all_periods","development","validation","holdout_exposed"):
                ds=[e for e in events if e["medium"]==medium and keep(e) and (period=="all_periods" or e["period"]==period)]
                common=[e for e in ds if all(e["outcomes"][n]["status"]=="measured" for n in names_)]
                exits.append(dict(medium=medium,cohort=cohort,period=period,signals=len(ds),comparable=len(common),
                    policies={n:metrics([e["outcomes"][n] for e in common]) for n in names_}))
    regimes=[]
    for medium in (20,21):
        for cohort,keep in (("all_base",lambda e:True),("revival_laggard",lambda e:e["revival_laggard"] is True)):
            for field in ("index_above_ma20","index_above_ma100"):
                for state in (True,False):
                    for period in ("all_periods","development","validation","holdout_exposed"):
                        ds=[e for e in events if e["medium"]==medium and keep(e) and e["features"].get(field) is state and (period=="all_periods" or e["period"]==period)]
                        regimes.append(dict(medium=medium,cohort=cohort,field=field,state=state,period=period,signals=len(ds),
                            policies={n:metrics([e["outcomes"][n] for e in ds if e["outcomes"][n]["status"]=="measured"]) for n in ("t20_nostop_h30","t20_s5_h30","t20_wma_h30","t20_w10_h30")}))
    from .price_adjustment import price_basis
    report=dict(market_regimes=regimes,market_regime_definition="Equal-weight daily index proxy per market from adjusted closes (returns clipped at +-30%); above_ma20/ma100 = index level above its 20/100-session average at the signal week's last session. Not the official KOSPI/KOSDAQ index.",checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",requested_by="owner",
        price_basis=price_basis(),observed_calendar_start=str(calendar[0]),observed_calendar_end=str(calendar[-1]),
        signal_count=len(events),policies=dict(policies()),weekly_policies=dict(WEEKLY),exits=exits,
        condition_scan={p:scan([e for e in events if e["medium"]==21],p) for p in ("t20_wma_h30","t20_w10_h30","t20_nostop_h30")},
        holdout_exposed=True,earnings_verified=False,sector_verified=False,
        warning="Owner-requested exit variants compared separately; the frozen grid is unchanged. Conditions are ranked on development data only, with many comparisons (multiple-testing risk); validation and exposed-holdout figures are descriptive. Events overlap; no capital allocation. Exploratory only, no recommendations.")
    out=folder/("exploratory_user_exits_adjusted.json" if price_basis()=="adjusted" else "exploratory_user_exits.json")
    out.write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print("written",out,len(events))
if __name__=="__main__":main()
