"""Retrospective current-industry proxy; not historical membership evidence."""
import json
from pathlib import Path
from datetime import datetime,timezone,timedelta
from collections import defaultdict,Counter
from statistics import mean
from .exploratory_events import load,evaluate,END
from .weekly import weekly
from .sector import sector_history
from .revival import revival_features
from .laggards import classify
from .event_returns import summary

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
            flags={"former":f["former_leader"] if f else None,"early_revival":f["early_revival"] if f else None,"confirmed_revival":f["revived"] if f else None,"emerging_laggard":p["emerging_laggard"] if p else None,"revival_laggard":(f["early_revival"] and p["emerging_laggard"]) if f and p else None}
            for k,v in flags.items():
                state="unknown" if v is None else "yes" if v else "no"
                groups[d["medium"],k,state].append(d)
            count[d["medium"]]+=1
        out=[]
        for (medium,feature,state),ds in sorted(groups.items()):
            e=[d["exits"]["T2_target20"] for d in ds if all(x["status"]=="measured" for x in d["exits"].values())]
            out.append(dict(medium=medium,feature=feature,state=state,unique_stocks=len({d["code"] for d in ds}),**summary(d["event"] for d in ds),target20_comparable=len(e),target20_mean=mean(x["net"] for x in e) if e else None))
        report.update(status="provisional_proxy_only",groups=out,base_signals=dict(count),sector_week_count=len(history),observed_sessions=len(calendar),unpaired_dates=unpaired,comparisons="Compare yes and no within each feature; unknown is not false. Current membership creates selection and look-ahead bias.")
    (folder/"exploratory_sector.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=2)+"\n")
if __name__=="__main__":main()
