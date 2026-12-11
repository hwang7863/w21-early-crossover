"""Owner-described weekly signal (2026-12-11): the 5-week average (pink on the owner's chart) breaking up
through the 10-week (blue), 20-week (gold) and 60-week (green) averages after a bottom.

Signal types per stock and completed week (no look-ahead; all averages use closes up to that week):
  x10        5w crosses above 10w
  x20        5w crosses above 20w (closest to the existing W21 cross; reference)
  x60_stack  5w crosses above 60w while already above 10w and 20w (pink through green)
  all_above  first week 5w is above 10w, 20w and 60w together after not being so the week before
Flags: flat_base (5w line within a 12% band over weeks t-8..t-2, decline ended) and narrowing (5w/20w gap
rising for 3 weeks into the signal) describe the owner's 'bottom, flatten, narrow, break' shape.
Each requires a bottom: >=30% drawdown within the last 60 weeks and >=10% rebound from its low, and the
same type must not have fired in the prior 8 weeks. Entry next session open; exits from the existing
simulators (+20% target; none / daily -5% / weekly -7% / weekly -10%). Exploratory, no recommendations.
"""
import json
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
from .exploratory_events import load,END
from .exploratory_exits import period_of,metrics
from .exploratory_user_exits import run,weekly_closes,index_trend,trend_at
from .exploratory_leaders import attention_days,recently_attended,volume_rebound,peer_kinds,POLICIES
from .weekly import weekly

FIRST="2021-12-01"
TYPES=("x10","x20","x60_stack","all_above")

def sma(closes,i,n):
    return sum(closes[i-n+1:i+1])/n if i>=n-1 else None

def stack_signals(bars,first=FIRST,cooldown=8):
    """[(week, type, info)] for one stock's consecutive weekly bars."""
    out=[];last=defaultdict(lambda:-99)
    closes=[b["close"] for b in bars]
    for i in range(61,len(bars)):
        if str(bars[i]["week"])<first:continue
        if any((bars[k]["week"]-bars[k-1]["week"]).days!=7 for k in range(i-60,i+1)):continue
        now={n:sma(closes,i,n) for n in (5,10,20,60)};prev={n:sma(closes,i-1,n) for n in (5,10,20,60)}
        window=bars[i-60:i+1];peak=window[0]["high"];dd=0
        for x in window[1:]:
            dd=max(dd,1-x["low"]/peak);peak=max(peak,x["high"])
        rebound=closes[i]/min(x["low"] for x in window)-1
        if dd<.30 or rebound<.10:continue
        rising=now[5]>prev[5]
        ma5=[sma(closes,k,5) for k in range(i-8,i+1)]
        ma20=[sma(closes,k,20) for k in range(i-2,i+1)]
        # Owner's shape: 5w line bottomed and went flat (weeks i-8..i-2 within a 12% band, decline over),
        # then the gap to the 20w line narrowed for 3 weeks into the break.
        flat=max(ma5[:7])/min(ma5[:7])-1<=.12 and ma5[6]>=ma5[0]*.95
        gaps=[a/b-1 for a,b in zip(ma5[6:],ma20)]
        narrowing=gaps[0]<gaps[1]<gaps[2]
        fired={
         "x10":rising and prev[5]<=prev[10] and now[5]>now[10],
         "x20":rising and prev[5]<=prev[20] and now[5]>now[20],
         "x60_stack":rising and prev[5]<=prev[60] and now[5]>now[60] and now[5]>now[10] and now[5]>now[20],
         "all_above":rising and all(now[5]>now[n] for n in (10,20,60)) and not all(prev[5]>prev[n] for n in (10,20,60))}
        for t,ok in fired.items():
            if ok and i-last[t]>cooldown:
                out.append((bars[i]["week"],t,dict(drawdown=dd,rebound=rebound,gap60=now[5]/now[60]-1,flat_base=flat,narrowing=narrowing)))
                last[t]=i
    return out

COHORTS=(("all",lambda e:True),
 ("flat_narrowing",lambda e:e["flat_base"] and e["narrowing"]),
 ("flat_narrowing_leader_volume",lambda e:e["flat_base"] and e["narrowing"] and e["kind"]=="leader" and e["volume_rebound"] is True),("leader",lambda e:e["kind"]=="leader"),
 ("leader_volume_rebound",lambda e:e["kind"]=="leader" and e["volume_rebound"] is True),
 ("leader_attention_volume_rebound",lambda e:e["kind"]=="leader" and e["attention"] is True and e["volume_rebound"] is True),
 ("index_up",lambda e:e["index_above_ma100"] is True))

def summarize(events):
    out=[]
    for t in TYPES:
        for name,keep in COHORTS:
            for period in ("all_periods","development","validation","holdout_exposed"):
                ds=[e for e in events if e["type"]==t and keep(e) and (period=="all_periods" or e["period"]==period)]
                common=[e for e in ds if all(e["outcomes"][n]["status"]=="measured" for n in POLICIES)]
                out.append(dict(type=t,cohort=name,period=period,signals=len(ds),comparable=len(common),unique_stocks=len({e["code"] for e in common}),
                    policies={n:metrics([e["outcomes"][n] for e in common]) for n in POLICIES}))
    return out

def main():
    folder=Path("research/status")
    mapping=json.loads((folder/"industry_mapping.json").read_text())
    rows,calendar,names,quality,unpaired=load()
    asof=min(END,max(calendar))
    prices={(x["code"],x["date"]):x for x in rows}
    bars=weekly(rows,calendar,asof)
    info=peer_kinds(rows,calendar,asof,mapping["membership"],bars)
    attention=attention_days(rows);trend=index_trend(rows,calendar);wk=weekly_closes(rows,calendar,asof)
    events=[]
    for code,b in bars.items():
        for week,t,extra in stack_signals(b):
            e=dict(code=code,name=names.get(code),week=week,type=t,period=period_of(week),**extra,
                attention=recently_attended(attention.get(code,[]),calendar,week),volume_rebound=volume_rebound(b,week),
                **info(code,week),**trend_at(trend,code.split(":")[0],week))
            e["outcomes"]=run(dict(code=code,week=week),calendar,prices,wk,20)
            events.append(e)
    from .price_adjustment import price_basis
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",requested_by="owner",price_basis=price_basis(),
        observed_calendar_start=str(calendar[0]),observed_calendar_end=str(calendar[-1]),
        signal_counts={t:sum(e["type"]==t for e in events) for t in TYPES},policies=list(POLICIES),groups=summarize(events),
        note="60-week averages need 61 weeks of history, so with data from 2021-06 the first possible signals are in 2022-08; development is therefore shorter than for the 20/21-week study.",
        holdout_exposed=True,earnings_verified=False,sector_verified=False,
        warning="Owner-described moving-average stack signal, compared separately from the frozen W21 cross. Events overlap across types. Exploratory only, no recommendations.")
    out=folder/("exploratory_ma_stack_adjusted.json" if price_basis()=="adjusted" else "exploratory_ma_stack.json")
    out.write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print("written",out,report["signal_counts"])
if __name__=="__main__":main()
