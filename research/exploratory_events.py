"""Exploratory raw-price event study, NOT the locked confirmatory backtest.
All available paired observations in the research span; no parameter optimization.
"""
from collections import Counter,defaultdict
from datetime import date,datetime,timezone,timedelta
from pathlib import Path
import json
from .live_scan import query
from .ingest import decode_snapshot
from .weekly import weekly,signal
from .event_returns import event_return,summary
from .price_audit import audit
from .exits import compare_exits, POLICIES, simulate
from statistics import mean

START=date(2021,6,1)
FIRST=date(2021,12,1)
END=date(2026,11,30)
LAST=END

def load(keep=(),adjusted=None):
    """keep: optional extra decoded fields (e.g. krx_change) copied into rows; default output unchanged."""
    bounds=(START.strftime("%Y%m%d"),END.strftime("%Y%m%d"))
    manifest=query("""SELECT market,trade_date,row_count,1 packed FROM packed_daily WHERE trade_date BETWEEN ? AND ?
    UNION ALL SELECT market,trade_date,row_count,0 packed FROM raw_daily WHERE trade_date BETWEEN ? AND ?
    ORDER BY trade_date,market""",bounds*2)
    keys=[(x["market"],x["trade_date"]) for x in manifest]
    if len(set(keys))!=len(keys):raise ValueError("duplicate snapshots")
    counts=Counter(d for m,d in keys)
    common={d for d,n in counts.items() if n==2}
    calendar=[datetime.strptime(d,"%Y%m%d").date() for d in sorted(common)]
    if not calendar:raise ValueError("no sessions")
    rows=[];names={};quality=Counter()
    for offset in range(0,len(manifest),8):
        for packed in (0,1):
            batch=[x for x in manifest[offset:offset+8] if x["packed"]==packed and x["trade_date"] in common]
            if not batch:continue
            table="packed_daily" if packed else "raw_daily"
            field="hex(payload)" if packed else "payload"
            where=" OR ".join("(market=? AND trade_date=?)" for x in batch)
            params=[v for x in batch for v in (x["market"],x["trade_date"])]
            got=query(f"SELECT market,trade_date,row_count,{field} AS payload FROM {table} WHERE "+where,params)
            if {(x["market"],x["trade_date"],x["row_count"]) for x in got}!={(x["market"],x["trade_date"],x["row_count"]) for x in batch}:raise ValueError("snapshot changed")
            for x in got:
                payload=bytes.fromhex(x["payload"]) if packed else x["payload"]
                for row in decode_snapshot(x["market"],x["trade_date"],payload,x["row_count"],bool(packed)):
                    quality[row["quality"]]+=1
                    if row["quality"]!="ok_raw":continue
                    row["code"]=row["market"]+":"+row["code"]
                    if row["turnover"]>0:
                        code=row["code"]
                        names[code]=row["name"]
                        item=dict(code=code,date=row["date"],tradable=True,**{k:float(row[k]) for k in ("open","high","low","close","turnover")})
                        for k in keep:item[k]=None if row.get(k) is None else float(row[k])
                        rows.append(item)
    from .price_adjustment import price_basis,load_factors,apply_factors
    if adjusted is None:adjusted=price_basis()=="adjusted"
    if adjusted:
        factors,_,factor_end=load_factors()
        if factor_end<str(max(calendar)):raise ValueError("adjustment factors older than price window")
        apply_factors(rows,factors)
    return rows,calendar,names,quality,sorted(set(counts)-common)

def market_features(bars):
    """Equal-weight raw-price market proxy, using only completed weeks."""
    weekly_returns=defaultdict(list)
    for code,series in bars.items():
        market=code.split(":")[0]
        for a,b in zip(series,series[1:]):
            if b["week"]-a["week"]!=timedelta(days=7):continue
            weekly_returns[market,b["week"]].append(b["close"]/a["close"]-1)
    out={}
    for (market,w),rs in sorted(weekly_returns.items()):
        prior=[weekly_returns.get((market,w-timedelta(weeks=i)),[]) for i in range(4)]
        if any(len(p)<100 for p in prior):continue
        cumulative=1
        for p in prior:cumulative*=1+mean(p)
        out[market,w]=dict(return4=cumulative-1,breadth=mean(v>0 for v in rs),members=len(rs))
    return out

def evaluate(rows,calendar,names):
    prices={(x["code"],x["date"]):x for x in rows}
    if len(prices)!=len(rows):raise ValueError("duplicate prices")
    issues=audit(rows,calendar)["findings"]
    groups=defaultdict(list);details=[]
    weekly_bars=weekly(rows,calendar,min(END,max(calendar)))
    market=market_features(weekly_bars)
    for code,bars in weekly_bars.items():
        for i,b in enumerate(bars):
            w=b["week"]
            if not FIRST<=w<=LAST:continue
            for medium in (20,21):
                sig=signal(bars[max(0,i-25):i+1],medium)
                if not sig or sig["phase"] not in ("cross","pre_cross"):continue
                e=event_return(dict(code=code,**sig),calendar,prices,hold=20,cost=.005)
                # Preserve all raw outcomes, including unresolved events; flag potential discontinuities.
                lo=bars[max(0,i-25)]["week"]-timedelta(days=4)
                future=[d for d in calendar if d>w][:30]
                hi=future[-1] if future else w
                flags=[x for x in issues.get(code,[]) if str(lo)<=x["date"]<=str(hi)]
                models=["cross" if sig["phase"]=="cross" else "pre_cross"]
                if sig["base_reversal"]:models.append(models[0]+"_base")
                name=names.get(code)
                d=dict(code=code,name=name,market_context=market.get((code.split(":")[0],w)),turnover_ratio=sig["turnover_ratio"],medium=medium,week=w,phase=sig["phase"],base=sig["base_reversal"],drawdown=sig["drawdown"],rebound=sig["rebound"],sma5=sig["sma5"],sma_medium=sig["sma_medium"],flags=flags,event=e)
                if e["status"]=="measured":
                    d["entry_open"]=float(prices[code,e["entry_date"]]["open"])
                    d["exit_close"]=float(prices[code,e["exit_date"]]["close"])
                d['exits']=compare_exits(dict(code=code,week=w),calendar,prices,cost=.005)
                if d["phase"]=="cross" and d["base"]:
                    d["target_horizons"]={f"{hold}_{target}":simulate(dict(code=code,week=w),calendar,prices,hold=hold,target=target/100,cost=.005) for hold in (15,20,30) for target in (20,30)}
                details.append(d)
                for model in models:groups[medium,model].append(d)
    stats=[]
    for (m,model),ds in sorted(groups.items()):
        clean=[d for d in ds if not d["flags"]]
        stats.append(dict(medium=m,model=model,raw=summary(d["event"] for d in ds),without_detected_flags=summary(d["event"] for d in clean),flagged=len(ds)-len(clean),unique_stocks=len({d["code"] for d in ds})))
    pool=[d for d in details if d["medium"]==21 and d["phase"]=="cross" and d["base"] and not d["flags"] and d["event"]["status"]=="measured"]
    def examples(items):
        seen=set();out=[]
        for d in items:
            if d["code"] in seen:continue
            seen.add(d["code"]);out.append(d)
            if len(out)==10:break
        return out
    wins=examples(sorted((d for d in pool if d["event"]["net"]>=.20),key=lambda d:(d["week"],d["code"])))
    losses=examples(sorted((d for d in pool if d["event"]["net"]<0),key=lambda d:(d["week"],d["code"])))
    exit_stats=[]
    for (m,model),ds in sorted(groups.items()):
        for cohort,items in (("all_raw",ds),("no_detected_flags",[d for d in ds if not d["flags"]])):
            common=[d for d in items if all(d["exits"][k]["status"]=="measured" for k in POLICIES)]
            for k in POLICIES:
                all_e=[d["exits"][k] for d in items]
                es=[d["exits"][k] for d in common]
                valid=[e for e in all_e if e["status"]=="measured"]
                wins_r=[e["net"] for e in es if e["net"]>0]
                losses_r=[-e["net"] for e in es if e["net"]<0]
                exit_stats.append(dict(medium=m,model=model,cohort=cohort,policy=k,total=len(items),
                    policy_measured=len(valid),policy_unresolved=len(items)-len(valid),
                    comparable=len(es),excluded_from_comparison=len(items)-len(es),
                    mean_return=mean(e["net"] for e in es) if es else None,
                    median_return=__import__("statistics").median(e["net"] for e in es) if es else None,
                    win_rate=mean(e["net"]>0 for e in es) if es else None,
                    payoff=mean(wins_r)/mean(losses_r) if wins_r and losses_r else None,
                    mean_holding_sessions=mean(e["sessions"] for e in es) if es else None,
                    ambiguous=sum(e["ambiguous"] for e in es),
                    exit_reasons=dict(Counter(e["reason"] for e in es)),
                    worst_return=min((e["net"] for e in es),default=None)))
    return stats,details,wins,losses,exit_stats

def main():
    rows,calendar,names,quality,unpaired=load()
    stats,details,wins,losses,exit_stats=evaluate(rows,calendar,names)
    monthly=[]
    months=defaultdict(list)
    for d in details:
        if d["medium"]==21 and d["phase"]=="cross" and d["base"]:
            months[d["week"].strftime("%Y-%m")].append(d)
    for month,ds in sorted(months.items()):
        monthly.append(dict(month=month,**summary(d["event"] for d in ds)))
    turnover_groups=defaultdict(list)
    for d in details:
        if d["phase"]!="cross" or not d["base"]:continue
        ratio=d["turnover_ratio"]
        bucket="unknown" if ratio is None else "under_1" if ratio<1 else "1_to_1_5" if ratio<1.5 else "1_5_to_2" if ratio<2 else "2_or_more"
        turnover_groups[d["medium"],bucket].append(d)
    turnover_comparison=[]
    for (medium,bucket),ds in sorted(turnover_groups.items()):
        for cohort,items in (("all_raw",ds),("no_detected_flags",[d for d in ds if not d["flags"]])):
            matched=[d for d in items if all(x["status"]=="measured" for x in d["exits"].values())]
            by_month=defaultdict(list)
            for d in items:by_month[d["week"].strftime("%Y-%m")].append(d)
            turnover_comparison.append(dict(medium=medium,bucket=bucket,cohort=cohort,
                unique_stocks=len({d["code"] for d in items}),**summary(d["event"] for d in items),
                comparable=len(matched),exit_mean={k:mean(d["exits"][k]["net"] for d in matched) if matched else None for k in POLICIES},
                monthly=[dict(month=m,**summary(d["event"] for d in md)) for m,md in sorted(by_month.items())]))
    horizon_comparison=[]
    for medium in (20,21):
        ds=[d for d in details if d["medium"]==medium and "target_horizons" in d]
        for target in (20,30):
            keys=[f"{h}_{target}" for h in (15,20,30)]
            common=[d for d in ds if all(d["target_horizons"][k]["status"]=="measured" for k in keys)]
            for hold,k in zip((15,20,30),keys):
                all_measured=[d["target_horizons"][k] for d in ds if d["target_horizons"][k]["status"]=="measured"]
                es=[d["target_horizons"][k] for d in common]
                hits=[e for e in es if e["reason"] in ("target","target_gap")]
                horizon_comparison.append(dict(medium=medium,target=target,max_sessions=hold,total=len(ds),measured=len(all_measured),comparable=len(es),unresolved=len(ds)-len(all_measured),
                    target_hit_rate=len(hits)/len(es) if es else None,mean_return=mean(e["net"] for e in es) if es else None,
                    win_rate=mean(e["net"]>0 for e in es) if es else None,mean_sessions=mean(e["sessions"] for e in es) if es else None,
                    median_target_sessions=__import__("statistics").median(e["sessions"] for e in hits) if hits else None,
                    target_timing=dict(Counter("1-5" if e["sessions"]<=5 else "6-10" if e["sessions"]<=10 else "11-15" if e["sessions"]<=15 else "16-20" if e["sessions"]<=20 else "21-30" for e in hits))))
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",signal_window=[FIRST,min(LAST,max(calendar))],first_signal=min((d["week"] for d in details),default=None),last_signal=max((d["week"] for d in details),default=None),monthly_21_base=monthly,target_horizon_comparison=horizon_comparison,target_horizon_definition="Immediate hypothetical net 20/30 percent target exit, otherwise close on 15/20/30th observed session. 30 trading sessions approximates six weeks. No stop in this comparison; existing stop tests retained. Common measurable cohort per target, not a portfolio.",turnover_comparison=turnover_comparison,turnover_definition="Signal-week traded value divided by previous ten completed weeks mean; buckets fixed for descriptive exploration only, not a new selection rule.",event_count=len(details),observed_calendar_start=min(calendar),observed_calendar_end=max(calendar),observed_sessions=len(calendar),unpaired_dates=unpaired,quality=dict(quality),hold_sessions=20,round_trip_cost=.005,groups=stats,exit_comparison=exit_stats,success_examples=wins,failure_examples=losses,adjusted_prices_verified=False,calendar_verified=False,sector_verified=False,earnings_verified=False,holdout_exposed=True,warning="Raw KRX prices and observed paired sessions only. No verified corporate action adjustment, historical sectors or financials, or execution proof. Repeated signals overlap. Examples are illustrative subsets, not evidence of efficacy. All analyzed dates are exposed and must not be represented as untouched holdout in future research. Display names are latest observed labels only. Exit simulations use daily OHLC, conservative stop-first for ambiguous bars, hypothetical fills and a common measured cohort; not portfolio returns. No recommendations.")
    from .price_adjustment import price_basis
    basis=price_basis()
    # Signal-year outcomes for the 21-week base-reversal cross, kept in the summary for both price bases.
    by_year=defaultdict(list)
    for d in details:
        if d["medium"]==21 and d["phase"]=="cross" and d["base"]:by_year[d["week"].year].append(d)
    report["price_basis"]=basis
    report["by_year_21_base"]=[dict(year=y,**{k:(lambda es:dict(measured=len(es),target_hit_rate=mean(e["reason"] in ("target","target_gap") for e in es),mean_return=mean(e["net"] for e in es),median_return=__import__("statistics").median(e["net"] for e in es)) if es else dict(measured=0))([d["target_horizons"][k] for d in ds if d["target_horizons"][k]["status"]=="measured"]) for k in ("20_20","30_20","30_30")}) for y,ds in sorted(by_year.items())]
    if basis=="adjusted":
        report["adjusted_prices_verified"]=False
        report["warning"]="KRX base-price adjusted OHLC (research.price_adjustment); single-source factors included; not reconciled with DART. "+report["warning"]
        Path("research/status/exploratory_full_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,separators=(",",":"))+"\n")
        return
    p=Path("research/status/exploratory_full.json")
    p.write_text(json.dumps(report,ensure_ascii=False,default=str,separators=(",",":"))+"\n")
    by_year=defaultdict(list)
    for d in details:by_year[d["week"].year].append(d)
    for year,items in sorted(by_year.items()):
        (p.parent/f"exploratory_full_{year}.json").write_text(json.dumps(items,ensure_ascii=False,default=str,separators=(",",":"))+"\n")
if __name__=="__main__":main()
