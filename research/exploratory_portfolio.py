"""Exploratory 20,000,000 KRW virtual portfolio on W21 base signals.

Separate from research.portfolio (which stays gated on verified prices/calendar).
Uses KRX base-price adjusted OHLC, observed calendar, existing signals and the same
exit rules as research.exits (target / stop / max sessions, stop-first on ambiguous bars).
Cash constrained, equal split of free cash across free slots, fractional units, no leverage,
no liquidity or fill guarantee. Research only; no orders or recommendations.
"""
import json,random
from bisect import bisect_right
from collections import Counter,defaultdict
from datetime import datetime,timezone
from math import isfinite
from pathlib import Path
from statistics import mean,median

INITIAL=20_000_000
COST=.005
PERIODS=(("development","2021-12-01","2023-12-31"),("validation","2024-01-01","2024-12-31"),("holdout_exposed","2025-01-01","2026-11-30"))
POLICIES={"t20_nostop_h30":(.20,None,30),"t20_s7_h15":(.20,.07,15),"t20_s10_h20":(.20,.10,20)}
SLOTS=(5,10)
SEEDS=range(5)

def trade_path(code,entry_index,days,prices,target,stop,hold,cost=COST):
    """Walk sessions from entry; returns (exit_index, net, reason). Missing bar after entry exits at the last close (flagged)."""
    entry=None;last=None
    for i in range(entry_index,min(len(days),entry_index+hold)):
        b=prices.get((code,days[i]))
        if b is None:
            if entry is None:return None
            return i-1,last/entry*(1-cost)-1,"forced_missing_bar"
        o,h,l,c=b["open"],b["high"],b["low"],b["close"]
        if entry is None:entry=o
        tp=entry*(1+target)/(1-cost) if target else None
        sl=entry*(1-stop)/(1-cost) if stop else None
        if sl and o<=sl:return i,o/entry*(1-cost)-1,"stop_gap"
        if tp and o>=tp:return i,o/entry*(1-cost)-1,"target_gap"
        if sl and l<=sl:return i,sl/entry*(1-cost)-1,"stop"
        if tp and h>=tp:return i,tp/entry*(1-cost)-1,"target"
        last=c
        if i==entry_index+hold-1:return i,c/entry*(1-cost)-1,"time"
    if entry is None:return None
    return None  # horizon runs past the data: not opened

def simulate(signals,days,prices,policy,slots,order="code",seed=0,initial=INITIAL):
    target,stop,hold=POLICIES[policy]
    by_entry=defaultdict(list)
    for s in signals:
        i=bisect_right(days,s["week"])
        if i<len(days):by_entry[i].append(s["code"])
    rng=random.Random(seed)
    cash=float(initial);open_={};trades=[];curve=[];skipped=Counter();peak=cash;mdd=0.;exposure=[]
    for i,d in enumerate(days):
        codes=sorted(set(by_entry.get(i,[])))
        if order=="random":rng.shuffle(codes)
        for code in codes:
            if code in open_:skipped["already_held"]+=1;continue
            if len(open_)>=slots:skipped["capacity"]+=1;continue
            path=trade_path(code,i,days,prices,target,stop,hold)
            if path is None:skipped["unresolved_entry_or_horizon"]+=1;continue
            budget=cash/(slots-len(open_))
            if budget<=0:skipped["cash"]+=1;continue
            entry=prices[code,d]["open"]
            open_[code]=dict(entry_i=i,exit_i=path[0],net=path[1],reason=path[2],units=budget*(1-0)/entry,basis=budget)
            cash-=budget
        # Exits settle at the exit session; proceeds fund entries from the next session.
        for code,p in list(open_.items()):
            if p["exit_i"]==i:
                cash+=p["basis"]*(1+p["net"])
                trades.append(dict(code=code,entry=str(days[p["entry_i"]]),exit=str(d),net=p["net"],reason=p["reason"],sessions=i-p["entry_i"]+1))
                del open_[code]
        held=0.
        for code,p in open_.items():
            b=prices.get((code,d))
            held+=p["units"]*b["close"]*(1-COST) if b else p["basis"]
        equity=cash+held
        peak=max(peak,equity);mdd=max(mdd,1-equity/peak)
        exposure.append(held/equity if equity>0 else 0)
        curve.append((str(d),equity))
    return dict(trades=trades,curve=curve,skipped=dict(skipped),mdd=mdd,exposure=mean(exposure) if exposure else 0,final=curve[-1][1] if curve else initial)

def metrics(result,days,initial=INITIAL):
    t=result["trades"];nets=[x["net"] for x in t]
    wins=[x for x in nets if x>0];losses=[-x for x in nets if x<0]
    years=(days[-1]-days[0]).days/365.2425
    streak=worst=0
    for x in nets:streak=streak+1 if x<0 else 0;worst=max(worst,streak)
    yearly={};prev=initial;year=None
    for d,e in result["curve"]:
        y=d[:4]
        if year and y!=year:yearly[year]=last/prev-1;prev=last
        year=y;last=e
    if year:yearly[year]=last/prev-1
    periods={}
    curve=dict(result["curve"])
    for name,a,b in PERIODS:
        pts=[(d,e) for d,e in result["curve"] if a<=d<=b]
        if len(pts)>1:
            start_val=[e for d,e in result["curve"] if d<a]
            base=start_val[-1] if start_val else initial
            periods[name]=pts[-1][1]/base-1
    return dict(final_value=round(result["final"]),total_return=result["final"]/initial-1,
        cagr=(result["final"]/initial)**(1/years)-1 if years>0 and result["final"]>0 else None,
        mdd=result["mdd"],trades=len(t),win_rate=len(wins)/len(nets) if nets else None,
        payoff=mean(wins)/mean(losses) if wins and losses else None,mean_trade=mean(nets) if nets else None,
        max_consecutive_losses=worst,mean_exposure=result["exposure"],
        min_equity=min(e for _,e in result["curve"]),exit_reasons=dict(Counter(x["reason"] for x in t)),
        yearly_return=yearly,period_return=periods,skipped=result["skipped"])

def run_grid(signal_sets,days,prices):
    out=[]
    for set_name,signals in signal_sets.items():
        for policy in POLICIES:
            for slots in SLOTS:
                base=metrics(simulate(signals,days,prices,policy,slots),days)
                rand=[metrics(simulate(signals,days,prices,policy,slots,order="random",seed=s),days) for s in SEEDS]
                finals=[r["final_value"] for r in rand]
                out.append(dict(signals=set_name,signal_count=len(signals),policy=policy,slots=slots,code_order=base,
                    random_order=dict(seeds=len(rand),final_min=min(finals),final_median=median(finals),final_max=max(finals),
                        mdd_median=median(r["mdd"] for r in rand),cagr_median=median(r["cagr"] for r in rand if r["cagr"] is not None))))
    return out

def main():
    from .exploratory_events import load,evaluate,END
    from .exploratory_exits import sector_flags
    folder=Path("research/status")
    rows,calendar,names,quality,unpaired=load(adjusted=True)
    asof=min(END,max(calendar))
    prices={}
    for x in rows:
        if all(isfinite(x[k]) and x[k]>0 for k in ("open","high","low","close")):prices[x["code"],x["date"]]=x
    _,details,_,_,_=evaluate(rows,calendar,names)
    mapping=json.loads((folder/"industry_mapping.json").read_text())
    flag=sector_flags(rows,calendar,asof,mapping["membership"])
    base=[dict(code=d["code"],week=d["week"]) for d in details if d["medium"]==21 and d["phase"]=="cross" and d["base"]]
    combo=[s for s in base if flag(s["code"],s["week"])]
    days=[d for d in calendar if d>=min(s["week"] for s in base)]
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",price_basis="krx_base_adjusted",
        initial=INITIAL,cost=COST,policies={k:dict(target=v[0],stop=v[1],max_sessions=v[2]) for k,v in POLICIES.items()},
        calendar_start=str(days[0]),calendar_end=str(days[-1]),
        results=run_grid({"all_base_21":base,"revival_laggard_21":combo},days,prices),
        warning="Exploratory virtual portfolio: adjusted raw KRX prices (not DART-reconciled), observed calendar, current-industry sector proxy, fractional units, no liquidity/slippage beyond 0.5% round trip, stop-first on ambiguous bars. Holdout 2025-2026 already exposed. Not a recommendation.")
    (folder/"exploratory_portfolio.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")

if __name__=="__main__":main()
