"""Owner-requested variant (2026-12-11): sector LEADERS instead of laggards, a turnover-backed rebound
in the weeks before the cross, and recent "attention" instead of the sector-revival flag.

Attention proxy: real-time search/view rankings have no free history, so a stock counts as recently
in the spotlight when it ranked in its market's top ATTENTION_TOP by daily turnover on any session in
the 20 sessions up to the signal week. Leader: top 20% of its current-industry peers by prior 3-week
return (research.laggards.classify). Volume rebound: one of the last 4 completed weeks (signal week
included) rose >= 10% on turnover >= 2x its prior 20-week average. All inputs end at the signal week.
Signals, entry (next session open), cost 0.5% and exit simulators are the existing ones. Exploratory.
"""
import json
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime,timezone,timedelta
from pathlib import Path
from .exploratory_events import load,evaluate,END
from .exploratory_exits import period_of,metrics
from .exploratory_user_exits import run,weekly_closes,index_trend,trend_at,WEEKLY,policies
from .weekly import weekly
from .sector import sector_history
from .revival import revival_features
from .laggards import classify

ATTENTION_TOP=30
ATTENTION_SESSIONS=20
POLICIES=("t20_nostop_h30","t20_s5_h30","t20_w7_h30","t20_w10_h30")

def attention_days(rows,top=ATTENTION_TOP):
    """{code: sorted sessions on which the stock ranked in its market's top-N by turnover}."""
    by=defaultdict(list)
    for x in rows:by[x["code"].split(":")[0],x["date"]].append((x["turnover"],x["code"]))
    out=defaultdict(list)
    for (market,d),items in by.items():
        for _,code in sorted(items,reverse=True)[:top]:out[code].append(d)
    for v in out.values():v.sort()
    return out

def recently_attended(days,calendar,week,sessions=ATTENTION_SESSIONS):
    i=bisect_right(calendar,week)
    if i<sessions:return None
    first=calendar[i-sessions];last=calendar[i-1]
    j=bisect_right(days,last)
    return j>0 and days[j-1]>=first

def volume_rebound(bars,week,lookback=4,rise=.10,surge=2.0):
    idx={b["week"]:i for i,b in enumerate(bars)}
    i=idx.get(week)
    if i is None or i<24:return None
    for k in range(i-lookback+1,i+1):
        a,b=bars[k-1],bars[k]
        if (b["week"]-a["week"]).days!=7:continue
        base=[x["turnover"] for x in bars[k-20:k]]
        if b["close"]/a["close"]-1>=rise and base and b["turnover"]>=surge*sum(base)/len(base):return True
    return False

def peer_kinds(rows,calendar,asof,membership,bars):
    records=[]
    for code,series in bars.items():
        m=membership.get(code)
        if not m:continue
        for a,b in zip(series,series[1:]):
            if b["week"]-a["week"]==timedelta(days=7):
                records.append(dict(week=b["week"],code=code,sector=m["industry_code"],ret=b["close"]/a["close"]-1,turnover=b["turnover"]))
    lookup={(x["week"],x["sector"]):x for x in sector_history(records,asof)}
    peers={(x["week"],x["code"]):x for x in classify(records,asof)}
    def info(code,week):
        p=peers.get((week,code));m=membership.get(code)
        f=revival_features(week,m["industry_code"],lookup) if m else None
        return dict(kind=p["kind"] if p else None,emerging_laggard=p["emerging_laggard"] if p else None,
            early_revival=f["early_revival"] if f else None)
    return info

COHORTS=(
 ("all_base",lambda e:True),
 ("leader",lambda e:e["kind"]=="leader"),
 ("laggard",lambda e:e["kind"]=="laggard"),
 ("attention",lambda e:e["attention"] is True),
 ("volume_rebound",lambda e:e["volume_rebound"] is True),
 ("leader_attention",lambda e:e["kind"]=="leader" and e["attention"] is True),
 ("leader_volume_rebound",lambda e:e["kind"]=="leader" and e["volume_rebound"] is True),
 ("attention_volume_rebound",lambda e:e["attention"] is True and e["volume_rebound"] is True),
 ("leader_attention_volume_rebound",lambda e:e["kind"]=="leader" and e["attention"] is True and e["volume_rebound"] is True),
 ("leader_attention_index_up",lambda e:e["kind"]=="leader" and e["attention"] is True and e["index_above_ma100"] is True),
 ("revival_laggard_reference",lambda e:e["early_revival"] is True and e["emerging_laggard"] is True),
)

def summarize(events):
    out=[]
    for medium in (20,21):
        for name,keep in COHORTS:
            for period in ("all_periods","development","validation","holdout_exposed"):
                ds=[e for e in events if e["medium"]==medium and keep(e) and (period=="all_periods" or e["period"]==period)]
                common=[e for e in ds if all(e["outcomes"][n]["status"]=="measured" for n in POLICIES)]
                out.append(dict(medium=medium,cohort=name,period=period,signals=len(ds),comparable=len(common),
                    unique_stocks=len({e["code"] for e in common}),
                    policies={n:metrics([e["outcomes"][n] for e in common]) for n in POLICIES}))
    return out

def build_events():
    """Shared by the leader and earnings studies: base cross signals with leader/attention/volume flags and exits."""
    folder=Path("research/status")
    mapping=json.loads((folder/"industry_mapping.json").read_text())
    rows,calendar,names,quality,unpaired=load()
    asof=min(END,max(calendar))
    prices={(x["code"],x["date"]):x for x in rows}
    _,details,_,_,_=evaluate(rows,calendar,names)
    bars=weekly(rows,calendar,asof)
    info=peer_kinds(rows,calendar,asof,mapping["membership"],bars)
    attention=attention_days(rows)
    trend=index_trend(rows,calendar)
    wk=weekly_closes(rows,calendar,asof)
    events=[]
    for d in details:
        if d["phase"]!="cross" or not d["base"]:continue
        code,week=d["code"],d["week"]
        e=dict(code=code,name=d.get("name"),week=week,period=period_of(week),medium=d["medium"],
            attention=recently_attended(attention.get(code,[]),calendar,week),
            volume_rebound=volume_rebound(bars.get(code,[]),week),
            **info(code,week),**trend_at(trend,code.split(":")[0],week))
        e["outcomes"]=run(dict(code=code,week=week),calendar,prices,wk,d["medium"])
        events.append(e)
    return events,calendar

def main():
    folder=Path("research/status")
    events,calendar=build_events()
    recent=[dict(code=e["code"],name=e["name"],week=str(e["week"]),medium=e["medium"],kind=e["kind"],attention=e["attention"],
        volume_rebound=e["volume_rebound"],t20_w10=e["outcomes"]["t20_w10_h30"].get("net"),t20_nostop=e["outcomes"]["t20_nostop_h30"].get("net"))
        for e in events if e["medium"]==21 and e["kind"]=="leader" and e["attention"] and str(e["week"])>="2026-06-01"]
    from .price_adjustment import price_basis
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",requested_by="owner",
        price_basis=price_basis(),observed_calendar_start=str(calendar[0]),observed_calendar_end=str(calendar[-1]),
        signal_count=len(events),definitions=dict(attention=f"top {ATTENTION_TOP} daily turnover in its market within {ATTENTION_SESSIONS} sessions up to the signal week (proxy for real-time search ranking)",
            leader="prior 3-week return rank >= 0.8 among current-industry peers",volume_rebound="a week among the last 4 with >=10% rise on >=2x prior 20-week average turnover"),
        policies=list(POLICIES),cohorts=summarize(events),recent_leader_attention_examples=recent[-40:],
        holdout_exposed=True,sector_verified=False,earnings_verified=False,
        warning="Owner-requested change after seeing one outcome (RFHIC); compared separately, original results retained. Current industries applied retrospectively; attention is a turnover proxy. Events overlap. Exploratory only, no recommendations.")
    out=folder/("exploratory_leaders_adjusted.json" if price_basis()=="adjusted" else "exploratory_leaders.json")
    out.write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print("written",out,len(events))
if __name__=="__main__":main()
