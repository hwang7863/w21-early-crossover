"""Owner request (2026-12-13): take half at +20%, trail the other half. Compared side by side with the existing
"sell everything at +20%" rule; the owner decides whether to change the exit philosophy.

Before +20% (net of 0.5% cost) the whole position follows the same rules as before: weekly-close stop -7% or -10%
executed at the next open, max 30 sessions. At +20% (gap fills at the open) a fraction is sold. The rest trails:
from the next session it is sold when the price falls 10% (or 15%) below the highest high since entry (a stop order;
a gap below fills at the open). The remainder ends at the session limit at the close. Each part pays the 0.5% cost.
  half_trail10_h30 : sell half at +20%, trail 10%, everything out by session 30 (owner's 30-session limit kept)
  half_trail10_h60 : same, remainder may run to session 60 (breaks the 30-session limit; shown for comparison)
  half_trail15_h30 : trail 15%
  full_trail10_h30 : sell nothing at +20%, trail all of it (comparison)
  fixed            : the existing rule (sell all at +20%)
Exploratory; uses exploratory_pullback events (owner's weekly patterns). Same-session order unknown: stops first.
"""
import json
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean
from .exploratory_pullback import build_events
from .exploratory_exits import period_of,metrics
from .exploratory_breakout import sequential,COST
from .weekly import week_end

VARIANTS={"fixed":(1.0,None,30),"half_trail10_h30":(.5,.10,30),"half_trail10_h60":(.5,.10,60),
    "half_trail15_h30":(.5,.15,30),"full_trail10_h30":(0.0,.10,30)}
STOPS={"w7":.07,"w10":.10}

def simulate_split(series,k,entry,stop,pos,calendar,sell=.5,trail=.10,hold=30,target=.20):
    tp=entry*(1+target)/(1-COST)
    def week_close(j):
        x=series[j];i=pos[x["date"]];nxt=calendar[i+1] if i+1<len(calendar) else None
        return (nxt is None or week_end(nxt)!=week_end(x["date"])) and x["close"]<=entry*(1-stop)
    def net(p):return p/entry*(1-COST)-1
    pending=week_close(k);hit=None
    for j in range(k+1,min(k+31,len(series))):
        x=series[j]
        if pos.get(x["date"])!=pos.get(series[j-1]["date"])+1:return dict(status="unresolved_gap")
        if pending:
            if x["open"]>=tp:hit=(j,x["open"]);break
            return dict(status="measured",sessions=j-k,net=net(x["open"]),reason="weekly_stop",ambiguous=False)
        if x["open"]>=tp:hit=(j,x["open"]);break
        if x["high"]>=tp:hit=(j,tp);break
        if j==k+30:return dict(status="measured",sessions=j-k,net=net(x["close"]),reason="time",ambiguous=False)
        pending=week_close(j)
    if hit is None:return dict(status="incomplete_horizon")
    j,price=hit;first=net(price)
    if sell>=1:return dict(status="measured",sessions=j-k,net=first,reason="target",ambiguous=False)
    peak=series[j]["high"]
    for m in range(j+1,min(k+1+hold,len(series))):
        x=series[m]
        if pos.get(x["date"])!=pos.get(series[m-1]["date"])+1:return dict(status="unresolved_gap")
        level=peak*(1-trail)
        if x["open"]<=level:rest=net(x["open"]);why="trail_gap"
        elif x["low"]<=level:rest=net(level);why="trail"
        elif m==k+hold:rest=net(x["close"]);why="time"
        else:
            peak=max(peak,x["high"]);continue
        return dict(status="measured",sessions=m-k,net=sell*first+(1-sell)*rest,reason="target_then_"+why,ambiguous=False,
            first_part=first,rest_part=rest)
    return dict(status="incomplete_horizon")

def main():
    events,calendar,pos,by=build_events()
    for e in events:
        s=by[e["code"]];k={x["date"]:i for i,x in enumerate(s)}[date.fromisoformat(e["entry_date"])]
        e["split"]={f"{v}|{st}":simulate_split(s,k,s[k]["open"],STOPS[st],pos,calendar,*VARIANTS[v]) for v in VARIANTS for st in STOPS}
    cohorts=(("all",lambda e:True),("leader",lambda e:e["kind"]=="leader"),("earnings_improving",lambda e:e["earnings"]=="improving"),
        ("leader_volume_rebound",lambda e:e["kind"]=="leader" and e["volume_rebound"] is True),
        ("leader_attention",lambda e:e["kind"]=="leader" and e["attention"]),
        ("leader_attention_earnings_improving",lambda e:e["kind"]=="leader" and e["attention"] and e["earnings"]=="improving"))
    keys=[f"{v}|{st}" for v in VARIANTS for st in STOPS]
    groups=[];seq={}
    for pat in ("uptrend_rebreak","bottom_first"):
        for name,keep in cohorts:
            ds=[e for e in events if e["pattern"]==pat and keep(e)]
            common=[e for e in ds if all(e["split"][x]["status"]=="measured" for x in keys)]
            for period in ("all_periods","development","validation","holdout_exposed"):
                cs=[e for e in common if period=="all_periods" or e["period"]==period]
                groups.append(dict(pattern=pat,cohort=name,period=period,comparable=len(cs),
                    policies={x:metrics([e["split"][x] for e in cs]) for x in keys}))
            for x in keys:
                seq[f"{pat}|{name}|{x}"]=sequential([dict(e,outcomes={"p":e["split"][x]}) for e in common],calendar,"p")
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",requested_by="owner",variants=VARIANTS,
        groups=groups,sequential={k:dict(trades=v["trades"],final_multiple=v["final_multiple"],max_drawdown=v["max_drawdown"],
            years={y:dict(trades=x["trades"],growth=x["growth"]) for y,x in v["years"].items()}) for k,v in seq.items()},
        warning="Owner-requested exit comparison; the 30-session limit is broken only in *_h60. Exploratory, no recommendations.")
    Path("research/status/exploratory_split_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print("written")
if __name__=="__main__":main()
