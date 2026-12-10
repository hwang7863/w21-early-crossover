"""Retrospective current-industry proxy; not historical membership evidence."""
import json
from pathlib import Path
from datetime import datetime,timezone,timedelta
from collections import defaultdict,Counter
from statistics import mean
from .exploratory_events import load,evaluate,END
from .weekly import weekly
from .sector import sector_history
from .revival import revival_features,extended_revival_features
from .laggards import classify
from .event_returns import summary

# VALIDATION_PROTOCOL.md section 6, by signal week.
PERIODS=(("development","2021-12-01","2023-12-31"),("validation","2024-01-01","2024-12-31"),("holdout_exposed","2025-01-01","2026-11-30"))
def period_of(week):
    for name,a,b in PERIODS:
        if a<=str(week)<=b:return name
    return "outside_research_window"
def horizon(ds,key):
    """Target-horizon outcome (net target, max sessions); unresolved events are counted, not dropped silently."""
    es=[d["target_horizons"][key] for d in ds if d.get("target_horizons",{}).get(key,{}).get("status")=="measured"]
    if not es:return dict(measured=0,unresolved=len(ds))
    return dict(measured=len(es),unresolved=len(ds)-len(es),target_hit_rate=mean(e["reason"] in ("target","target_gap") for e in es),mean_return=mean(e["net"] for e in es),win_rate=mean(e["net"]>0 for e in es))

def main():
    folder=Path("research/status")
    mapping=json.loads((folder/"industry_mapping.json").read_text())
    membership=mapping["membership"]
    coverage=len(membership)/mapping["universe_count"] if mapping["universe_count"] else 0
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),mapping_observed_at=mapping["observed_at"],coverage=coverage,mapped_count=len(membership),universe_count=mapping["universe_count"],historical_eligible=False,adjusted_prices_verified=False,earnings_verified=False,warning="Current industry codes retrospectively applied, not historical themes. Missing, delisted or changed memberships can bias results. No recommendations.")
    if coverage<.90:
        report.update(status="insufficient_mapping_coverage",groups=[],comparisons=[])
    else:
        rows,calendar,names,quality,unpaired=load()
        asof=min(END,max(calendar))
        records=[]
        for code,bars in weekly(rows,calendar,asof).items():
            m=membership.get(code)
            if not m:continue
            for a,b in zip(bars,bars[1:]):
                if b["week"]-a["week"]==timedelta(days=7):
                    records.append(dict(week=b["week"],code=code,sector=m["industry_code"],ret=b["close"]/a["close"]-1,turnover=b["turnover"]))
        history=sector_history(records,asof)
        lookup={(x["week"],x["sector"]):x for x in history}
        peers={(x["week"],x["code"]):x for x in classify(records,asof)}
        _,details,_,_,_=evaluate(rows,calendar,names)
        groups=defaultdict(list)
        count=Counter()
        for d in details:
            if d["phase"]!="cross" or not d["base"]:continue
            m=membership.get(d["code"])
            f=revival_features(d["week"],m["industry_code"],lookup) if m else None
            p=peers.get((d["week"],d["code"]))
            x=extended_revival_features(d["week"],m["industry_code"],lookup) if m else None
            flags={"all_base_signals":True,"former":f["former_leader"] if f else None,"early_revival":f["early_revival"] if f else None,"confirmed_revival":f["revived"] if f else None,"emerging_laggard":p["emerging_laggard"] if p else None,"revival_laggard":(f["early_revival"] and p["emerging_laggard"]) if f and p else None,
                "prior_laggard":p["kind"]=="laggard" if p else None,"prior_leader":p["kind"]=="leader" if p else None,
                "older_former_leader":x["older_former_leader"] if x else None,"older_early_revival":x["older_early_revival"] if x else None,
                "any_former_early_revival":x["any_former_early_revival"] if x else None,
                "any_revival_laggard":(x["any_former_early_revival"] and p["emerging_laggard"]) if x and p and x["any_former_early_revival"] is not None else None}
            for k,v in flags.items():
                state="unknown" if v is None else "yes" if v else "no"
                groups[d["medium"],k,state,"all_periods"].append(d)
                groups[d["medium"],k,state,period_of(d["week"])].append(d)
            count[d["medium"]]+=1
        out=[]
        for (medium,feature,state,period),ds in sorted(groups.items()):
            e=[d["exits"]["T2_target20"] for d in ds if all(x["status"]=="measured" for x in d["exits"].values())]
            out.append(dict(medium=medium,feature=feature,state=state,period=period,h30_t20=horizon(ds,"30_20"),h30_t30=horizon(ds,"30_30"),h20_t20=horizon(ds,"20_20"),unique_stocks=len({d["code"] for d in ds}),**summary(d["event"] for d in ds),target20_comparable=len(e),target20_mean=mean(x["net"] for x in e) if e else None))
        report.update(status="provisional_proxy_only",groups=out,base_signals=dict(count),sector_week_count=len(history),observed_sessions=len(calendar),unpaired_dates=unpaired,comparisons="Compare yes and no within each feature and period; unknown is not false. all_base_signals is the reference group. older_* and any_* are separate comparators for leaders older than 3-4 weeks (weeks 5-12). Current membership creates selection and look-ahead bias.")
    from .price_adjustment import price_basis
    report["price_basis"]=price_basis()
    (folder/("exploratory_sector_adjusted.json" if price_basis()=="adjusted" else "exploratory_sector.json")).write_text(json.dumps(report,ensure_ascii=False,default=str,indent=2)+"\n")
if __name__=="__main__":main()
