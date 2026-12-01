"""Seven-session exploratory audit; no trading signals and no adjusted-return claims."""
from collections import Counter, defaultdict
from decimal import Decimal
import json
from .ingest import iter_export

def audit(rows,limit=7):
    if not 2<=limit<=7: raise ValueError("limit must be 2..7")
    by=defaultdict(dict)
    for x in rows:
        key=(x["market"],x["code"])
        if key in by[x["date"]]: raise ValueError("duplicate security/date")
        by[x["date"]][key]=x
    dates=sorted(d for d,a in by.items() if {k[0] for k in a}=={"KOSPI","KOSDAQ"})[-limit:]
    daily=[]; changes=[]
    for i,d in enumerate(dates):
        a=by[d]; good={k:x for k,x in a.items() if x["quality"]=="ok_raw"}
        daily.append(dict(date=str(d),rows=len(a),quality=dict(Counter(x["quality"] for x in a.values())),
            turnover=str(sum((x["turnover"] for x in good.values()),Decimal(0)))))
        if not i: continue
        prev=by[dates[i-1]]
        common=set(prev)&set(a)
        valid=[k for k in common if prev[k]["quality"]==a[k]["quality"]=="ok_raw"]
        returns=[a[k]["close"]/prev[k]["close"]-1 for k in valid]
        changes.append(dict(from_date=str(dates[i-1]),to_date=str(d),matched=len(common),
            new_codes=len(set(a)-set(prev)),missing_codes=len(set(prev)-set(a)),valid_pairs=len(valid),
            up=sum(v>0 for v in returns),down=sum(v<0 for v in returns),flat=sum(v==0 for v in returns),
            raw_mean_change=str(sum(returns,Decimal(0))/len(returns)) if returns else None))
    return dict(days=len(dates),daily=daily,changes=changes,excluded_single_market_dates=[str(d) for d,a in sorted(by.items()) if {k[0] for k in a}!={"KOSPI","KOSDAQ"}],status="exploratory_only",warning="Raw unadjusted close changes between available snapshots, not verified consecutive exchange sessions or investment returns. No crossover or sector signals.")
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("sqlite_export");args=p.parse_args()
    print(json.dumps(audit(iter_export(args.sqlite_export)),ensure_ascii=False,indent=2))
