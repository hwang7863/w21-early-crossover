"""Owner's questions (2026-12-13): do stocks that reach +20% usually go on to +30%? Is it more likely to turn down
before +20%? Path statistics after entry for the owner's weekly patterns (exploratory_pullback events).

Per trade, from the entry open over the next 30 sessions (gross prices, before costs): highest high and lowest low,
the first session at +20% / +30% / +40%, whether a -7% / -10% low came before +20%, and among trades that reached +20%
the further peak within 30 sessions after that day (the "run after +20%"). Intraday order inside one session is unknown;
a session touching both +20% and -10% is counted as stop first (conservative)."""
import json
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean,median
from .exploratory_pullback import build_events

HOLD=30

def path(series,k,hold=HOLD):
    entry=series[k]["open"];n=min(len(series),k+1+hold)
    first={};low_first={};hi=lo=1.0
    for j in range(k,n):
        h=series[j]["high"]/entry;l=series[j]["low"]/entry
        for s in (.07,.10):
            if l<=1-s and s not in low_first:low_first[s]=j-k
        for t in (.2,.3,.4):
            if h>=1+t and t not in first:first[t]=j-k
        hi=max(hi,h);lo=min(lo,l)
    after=None
    if .2 in first:
        j0=k+first[.2];after=max(x["high"] for x in series[j0:min(len(series),j0+hold+1)])/(entry*1.2)
    return dict(complete=n==k+1+hold,max_gain=hi-1,max_loss=lo-1,first=first,low_first=low_first,run_after_20=after)

def summarize(ps):
    ps=[p for p in ps if p["complete"]]
    if not ps:return dict(n=0)
    hit20=[p for p in ps if .2 in p["first"]]
    def before(s):  # stop level touched before (or on the same session as) +20%
        return mean(s in p["low_first"] and (.2 not in p["first"] or p["low_first"][s]<=p["first"][.2]) for p in ps)
    return dict(n=len(ps),
        reach20=len(hit20)/len(ps),reach30=mean(.3 in p["first"] for p in ps),reach40=mean(.4 in p["first"] for p in ps),
        reach30_given20=mean(.3 in p["first"] for p in hit20) if hit20 else None,
        reach40_given20=mean(.4 in p["first"] for p in hit20) if hit20 else None,
        median_run_after_20=median(p["run_after_20"]-1 for p in hit20) if hit20 else None,
        down7_before_20=before(.07),down10_before_20=before(.10),
        median_sessions_to_20=median(p["first"][.2] for p in hit20) if hit20 else None,
        median_max_gain=median(p["max_gain"] for p in ps),median_max_loss=median(p["max_loss"] for p in ps))

def main():
    events,calendar,pos,by=build_events()
    for e in events:
        s=by[e["code"]];k={x["date"]:i for i,x in enumerate(s)}[date.fromisoformat(e["entry_date"])]
        e["path"]=path(s,k)
    cohorts=(("all",lambda e:True),("leader",lambda e:e["kind"]=="leader"),("earnings_improving",lambda e:e["earnings"]=="improving"),
        ("leader_volume_rebound",lambda e:e["kind"]=="leader" and e["volume_rebound"] is True),
        ("leader_attention",lambda e:e["kind"]=="leader" and e["attention"]),
        ("leader_attention_earnings_improving",lambda e:e["kind"]=="leader" and e["attention"] and e["earnings"]=="improving"))
    out=[]
    for pat in ("uptrend_rebreak","bottom_first"):
        for name,keep in cohorts:
            out.append(dict(pattern=pat,cohort=name,**summarize([e["path"] for e in events if e["pattern"]==pat and keep(e)])))
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",hold_sessions=HOLD,groups=out,
        warning="Gross price paths before costs; same-session order unknown (stop counted first). Exploratory.")
    Path("research/status/exploratory_excursion_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(out,ensure_ascii=False,default=str)[:2500])
if __name__=="__main__":main()
