"""Exploratory earnings filter (philosophy item 7) on the base cross signals, using unverified
receipt-specific XBRL standalone quarters (research.xbrl_quarters) known by the signal week.

Point in time: a quarter counts only from the weekday after its filing (available_on <= signal Friday);
later restatements never reach back. Consolidated figures first, separate if no consolidated quarter.
improving = latest quarter's operating profit and revenue both up year over year, or operating profit
turned positive year over year or quarter over quarter. Unknown (no filings yet, or latest quarter older than MAX_STALE_DAYS) is reported, never false.
"""
import json
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
from .exploratory_exits import metrics
from .exploratory_leaders import build_events,POLICIES
from .fundamentals import features
from . import xbrl_quarters

MAX_STALE_DAYS=200  # latest quarter must have ended within ~6.5 months of the signal (Q4 filings land by ~90 days)

def quarter_end(year,quarter):
    from calendar import monthrange
    from datetime import date
    m=quarter*3;return date(year,m,monthrange(year,m)[1])

def earnings_lookup(records,max_stale_days=MAX_STALE_DAYS):
    by=defaultdict(list)
    for x in records:by[x["code"]].append(x)
    def look(code,asof):
        rs=by.get(code)
        if not rs:return None
        for scope in ("CFS","OFS"):
            f=features(rs,code,asof,scope=scope,require_verified=False)
            if f["status"]=="reported":
                from datetime import datetime
                age=(datetime.strptime(asof,"%Y%m%d").date()-quarter_end(f["year"],f["quarter"])).days
                return f if age<=max_stale_days else None
        return None
    return look

def classify(f):
    if f is None:return None
    up=f.get("operating_growth_yoy") is not None and f["operating_growth_yoy"]>0 and (f.get("revenue_growth_yoy") or 0)>0
    turn=bool(f.get("turnaround_yoy")) or bool(f.get("turnaround_qoq"))
    if up or turn:return "improving"
    if f.get("operating_growth_yoy") is None and f.get("turnaround_yoy") is None and f.get("turnaround_qoq") is None:return None
    return "not_improving"

COHORTS=(("all_base",lambda e:True),
 ("leader_volume_rebound",lambda e:e["kind"]=="leader" and e["volume_rebound"] is True),
 ("leader",lambda e:e["kind"]=="leader"),
 ("revival_laggard",lambda e:e["early_revival"] is True and e["emerging_laggard"] is True))

def summarize(events):
    out=[]
    for medium in (20,21):
        for name,keep in COHORTS:
            for state in ("improving","not_improving","unknown"):
                for period in ("all_periods","development","validation","holdout_exposed"):
                    ds=[e for e in events if e["medium"]==medium and keep(e) and (e["earnings"] or "unknown")==state and (period=="all_periods" or e["period"]==period)]
                    common=[e for e in ds if all(e["outcomes"][n]["status"]=="measured" for n in POLICIES)]
                    out.append(dict(medium=medium,cohort=name,earnings=state,period=period,signals=len(ds),comparable=len(common),
                        policies={n:metrics([e["outcomes"][n] for e in common]) for n in POLICIES}))
    return out

def main():
    folder=Path("research/status")
    import os
    if os.environ.get("W21_EARNINGS_SOURCE")=="multi":
        from . import dart_multi
        records=dart_multi.build(dart_multi.load())[0]
    else:
        receipts=xbrl_quarters.load();records=xbrl_quarters.build(receipts)
    look=earnings_lookup(records)
    events,calendar=build_events()
    for e in events:
        f=look(e["code"].split(":")[1],e["week"].strftime("%Y%m%d"))
        e["earnings"]=classify(f)
    coverage=defaultdict(lambda:defaultdict(int))
    for e in events:
        if e["medium"]==21:coverage[e["period"]][e["earnings"] or "unknown"]+=1
    from .price_adjustment import price_basis
    summary=json.loads((folder/"xbrl_facts"/"summary.json").read_text()) if (folder/"xbrl_facts"/"summary.json").exists() else {}
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",price_basis=price_basis(),
        xbrl_receipts=len(receipts),xbrl_quarter_records=len(records),xbrl_collection=dict((k,summary.get(k)) for k in ("processed","remaining","inventory_complete")),
        coverage_21={p:dict(v) for p,v in coverage.items()},policies=list(POLICIES),cohorts=summarize(events),
        earnings_verified=False,holdout_exposed=True,
        warning="Unverified XBRL facts as filed; coverage is partial while collection runs, so unknown is common and not random. Q4 derived from annual minus nine months. Exploratory only, no recommendations.")
    out=folder/("exploratory_earnings_adjusted.json" if price_basis()=="adjusted" else "exploratory_earnings.json")
    if os.environ.get("W21_EARNINGS_SOURCE")=="multi":out=out.with_name(out.stem+"_multi.json")
    out.write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print("written",out,len(events),dict((p,dict(v)) for p,v in coverage.items()))
if __name__=="__main__":main()
