"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-18): owner's 'rose once, then settled' + machine-found calm trend +
market green, together. Sample = exploratory_discovery.sample (every liquid common share, turnover20 >= 3bn, every
week; entry next open; +20% / weekly -10% / 30 sessions; excess = net minus the mean of all samples entering that day).
  owner2 : pop >= 40% and gave back >= 35% of the rise ((peak-settle)/(peak-base), from pop/pullback), the same numbers
           as the pre-registered rise_settle_reignite rule; nothing new is tuned.
  calm   : 60-session volatility <= LOWVOL_CUT and slope_20w >= SLOPE_CUT (frozen 2026-12-15).
  green  : the stock's market had M3 and M5 both true at the session before entry (exploratory_market.state_before).
Judged cohort: owner2 & calm & green. Passes if in BOTH windows (2020-04..2022-07, 2022-08..2026-11) mean net > 0,
mean excess > 0 and week-block bootstrap p < 0.05, with n >= 30 per window. Other cohorts are reported, not judged.
Note: calm's cuts came from the 2020-22 window, so that window is in-sample for calm."""
import json
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from . import exploratory_discovery as dsc
from .signal_fields import LOWVOL_CUT,SLOPE_CUT

def gave_back(r):
    pop,pb=r["pop"],r["pullback"]
    return pb*(1+pop)/pop if pop>0 else 0.0

def tags(r,green):
    return dict(owner2=r["pop"]>=.40 and gave_back(r)>=.35,calm=r["volatility"]<=LOWVOL_CUT and r["slope_20w"]>=SLOPE_CUT,green=green)

COHORTS={"all":lambda t:True,"owner2":lambda t:t["owner2"],"calm":lambda t:t["calm"],"green":lambda t:t["green"],
         "owner2_calm":lambda t:t["owner2"] and t["calm"],"owner2_green":lambda t:t["owner2"] and t["green"],
         "calm_green":lambda t:t["calm"] and t["green"],"owner2_calm_green":lambda t:t["owner2"] and t["calm"] and t["green"]}

def stats(rows):
    if not rows:return dict(n=0)
    from statistics import mean
    p,weeks=dsc.block_p(rows)
    years=defaultdict(list)
    for r in rows:years[r["entry"][:4]].append(r)
    return dict(n=len(rows),weeks=weeks,mean_net=mean(r["net"] for r in rows),mean_excess=mean(r["excess"] for r in rows),
        hit_rate=sum(r["net"]>0 for r in rows)/len(rows),target_rate=sum(r["net"]>=.19 for r in rows)/len(rows),p_block=p,
        by_year={y:dict(n=len(v),mean_net=mean(r["net"] for r in v),mean_excess=mean(r["excess"] for r in v)) for y,v in sorted(years.items())})

def window(rows,calendar,names,first,last):
    from .exploratory_market import market_series,state_before
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    for s in by.values():s.sort(key=lambda x:x["date"])
    ms=market_series(by,calendar)
    sample=dsc.sample(rows,calendar,names,first,last)
    groups=defaultdict(list)
    for r in sample:
        st=state_before(ms,r["code"].split(":")[0],date.fromisoformat(r["entry"]))
        t=tags(r,bool(st and st["M3"] and st["M5"]))
        for name,f in COHORTS.items():
            if f(t):groups[name].append(r)
    out={k:stats(groups[k]) for k in COHORTS}
    out["recent_judged"]=[dict(name=r["name"],week=r["week"],net=r["net"]) for r in sorted(groups["owner2_calm_green"],key=lambda r:r["week"])[-8:]]
    return out

def main():
    from .unseen_test import window_loader,SIGNAL_END
    from . import exploratory_events as ev
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();res={"2022-08..2026-11":window(b[0],b[1],b[2],"2022-08-01","2026-11-30")};del b
    a=window_loader()();res["2020-04..2022-07"]=window(a[0],a[1],a[2],"2020-04-01",SIGNAL_END);del a
    def ok(s):return bool(s.get("n",0)>=30 and s["mean_net"]>0 and s["mean_excess"]>0 and s["p_block"]<.05)
    verdict={k:all(ok(w[k]) for w in res.values()) for k in COHORTS}
    Path("research/status/exploratory_combined_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered",judged="owner2_calm_green",passes=verdict["owner2_calm_green"],verdict_all=verdict,windows=res,
        warning="Judged cohort only; others reported. calm cuts are in-sample for 2020-22. Not a recommendation."),ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps({w:{k:{x:v[k].get(x) for x in ("n","mean_net","mean_excess","hit_rate","p_block")} for k in COHORTS} for w,v in res.items()},default=str)[:4000])
    print(verdict)
if __name__=="__main__":main()
