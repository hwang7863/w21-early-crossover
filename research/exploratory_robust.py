"""Robustness check of the owner's frozen rule on the 5 years we have (owner, 2026-12-11: "5 years is enough,
accepting lower accuracy"). Rule frozen before this run: breakout from a bottom box (intraday fill at the
limit), weekly picture (flat 5w bottom, narrowing 5w/20w gap, 5w within 3% of 10w) at the prior completed week,
traded in the top-30 daily turnover within 20 sessions, +20% target, weekly-close -10% stop, 30 sessions.

Questions answered, with the same code and data as exploratory_breakout:
  1. Neighbours: does the result survive nearby settings (box 10/12/15 sessions, surge 2.5/3/4x, limit 1.05/1.10/1.15)?
     A real effect should not depend on the exact numbers fitted to the two examples.
  2. Every calendar year separately.
  3. Bootstrap 95% interval of the mean return and hit rate (resampling calendar months, since signals cluster).
  4. Comparison: the same breakouts without the extra conditions (does the filter add anything?).
Exploratory; all years were already seen, so this checks fragility, it does not prove an edge.
"""
import json,random
from collections import defaultdict
from datetime import datetime,timezone,timedelta
from pathlib import Path
from statistics import mean
from bisect import bisect_right
from .exploratory_events import load,END
from .exploratory_exits import metrics
from .exploratory_leaders import attention_days
from .weekly import weekly,week_end
from .exploratory_breakout import triggers,fill,simulate,shape_at

STOP=("weekly",.10)
BOXES=(10,12,15);SURGES=(2.5,3.0,4.0);LIMITS=(1.05,1.10,1.15)
BASE=(12,3.0,1.10)

def bootstrap(events,reps=2000,seed=7):
    by=defaultdict(list)
    for e in events:by[e["entry_date"][:7]].append(e)
    months=list(by);rng=random.Random(seed);means=[];hits=[]
    if len(months)<3:return None
    for _ in range(reps):
        pick=[e for m in (rng.choice(months) for _ in months) for e in by[m]]
        if not pick:continue
        means.append(mean(e["net"] for e in pick));hits.append(mean(e["net"]>=.19 for e in pick))
    means.sort();hits.sort();q=lambda a,p:a[int(p*(len(a)-1))]
    return dict(mean_low=q(means,.025),mean_high=q(means,.975),hit_low=q(hits,.025),hit_high=q(hits,.975),
        share_of_resamples_above_zero=mean(m>0 for m in means))

def summary(events):
    if not events:return dict(n=0)
    nets=[e["net"] for e in events]
    years={}
    for e in events:
        y=years.setdefault(e["entry_date"][:4],[]);y.append(e["net"])
    return dict(n=len(events),stocks=len({e["code"] for e in events}),mean=mean(nets),hit=mean(x>=.19 for x in nets),
        win=mean(x>0 for x in nets),worst=min(nets),
        years={y:dict(n=len(v),mean=mean(v),hit=mean(x>=.19 for x in v)) for y,v in sorted(years.items())},
        bootstrap=bootstrap(events))

def main():
    rows,calendar,names,quality,unpaired=load()
    asof=min(END,max(calendar));pos={d:i for i,d in enumerate(calendar)}
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    for s in by.values():s.sort(key=lambda x:x["date"])
    bars=weekly(rows,calendar,asof);attention=attention_days(rows)
    combos=sorted({(b,s,BASE[2]) for b in BOXES for s in SURGES}|{(BASE[0],BASE[1],l) for l in LIMITS})
    results=[]
    for box,surge,limit in combos:
        rule=[];plain=[]
        for code,series in by.items():
            att=attention.get(code,[])
            for trig in triggers(series,box=box,surge=surge):
                t=trig["index"];day=series[t]["date"];i=pos[day]
                k,entry=fill(series,t,trig["box_high"]*limit)
                if k is None:continue
                o=simulate(series,k,entry,STOP,pos,calendar)
                if o["status"]!="measured":continue
                e=dict(code=code,name=names.get(code),entry_date=str(series[k]["date"]),net=o["net"])
                plain.append(e)
                prev_week=week_end(day)-timedelta(days=7)
                if not shape_at(bars.get(code,[]),prev_week):continue
                j=bisect_right(att,calendar[i-1]) if i>0 else 0
                if j>0 and att[j-1]>=calendar[max(0,i-20)]:rule.append(e)
        results.append(dict(box=box,surge=surge,limit=limit,base=(box,surge,limit)==BASE,rule=summary(rule),
            breakout_only=dict(n=len(plain),mean=mean(e["net"] for e in plain) if plain else None,
                hit=mean(e["net"]>=.19 for e in plain) if plain else None)))
        print(box,surge,limit,len(rule),len(plain),flush=True)
    ok=[r for r in results if r["rule"]["n"]]
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",requested_by="owner",
        rule="breakout(intraday) + weekly picture + top-30 turnover within 20 sessions; +20% / weekly -10% / 30 sessions; cost 0.5%",
        combos=results,
        neighbours_positive=sum(r["rule"]["mean"]>0 for r in ok),neighbours_total=len(ok),
        neighbours_beating_breakout_only=sum(r["rule"]["mean"]>r["breakout_only"]["mean"] for r in ok),
        warning="All years already seen; robustness check only. Months resampled for intervals. Not a recommendation.")
    from .price_adjustment import price_basis
    report["price_basis"]=price_basis()
    out=Path("research/status/exploratory_robust_adjusted.json")
    out.write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print("written",out)
if __name__=="__main__":main()
