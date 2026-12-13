"""Owner's two weekly patterns compared side by side (2026-12-13), with the earnings filter.

Owner: 비나텍 is good because (1) a leader that rose, rested above the 20w line and re-breaks, and (2) its business;
"the whole picture is an upward curve". 애니플러스 is weaker: "the whole curve is a downtrend that just popped up".

  uptrend_rebreak : 60w line rising over 8 weeks, 20w above 60w, close above 60w; the 20w line rose >= 10% over
                    20 weeks (it already ran); in weeks i-8..i-1 the 5w line dipped below the 10w line at least twice
                    while staying within 3% of the 20w line or above (a rest, not a breakdown); week i: rising 5w
                    crosses back above 10w.
  bottom_first    : drawdown >= 30% from the 60-week high, 5w below 20w in every week i-8..i-1, 5w flat in i-8..i-2
                    (12% band); week i: rising 5w crosses above 10w.
                    Tagged long_trend_down when the 60w line fell over the last 8 weeks (the owner's "downtrend curve").
Entry next session open after the signal week. +20% target, 30 sessions, stops none / weekly -7% / weekly -10%,
cost 0.5%. Earnings from the fast major-account source (dart_multi), each quarter usable from the weekday after its
own receipt; "improving" = operating profit and revenue up year on year, or a turnaround. Exploratory; data from
2021-06 so 60-week lines exist from about 2022-08; all periods already seen.
"""
import json
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime,timezone,timedelta
from pathlib import Path
from statistics import mean
from .exploratory_events import load,END
from .exploratory_exits import period_of,metrics
from .exploratory_leaders import attention_days,recently_attended,volume_rebound,peer_kinds
from .exploratory_breakout import simulate,sequential
from .exploratory_earnings import earnings_lookup,classify
from .weekly import weekly
from . import dart_multi

STOPS={"t20_nostop":None,"t20_w7":("weekly",.07),"t20_w10":("weekly",.10)}
COOLDOWN=8

def ma(c,k,n):return sum(c[k-n+1:k+1])/n

def patterns(bars,cooldown=COOLDOWN):
    """[(index, pattern, info)] for one stock's weekly bars; uses completed weeks up to i only."""
    out=[];last=defaultdict(lambda:-99);c=[b["close"] for b in bars]
    for i in range(68,len(bars)):
        if any((bars[k]["week"]-bars[k-1]["week"]).days!=7 for k in range(i-67,i+1)):continue
        m5,m5p=ma(c,i,5),ma(c,i-1,5);m10,m10p=ma(c,i,10),ma(c,i-1,10)
        if not(m5>m5p and m5p<=m10p and m5>m10):continue
        m20=ma(c,i,20);m60=ma(c,i,60);m60b=ma(c,i-8,60)
        info=dict(long_trend_down=m60<m60b,close_vs_60=c[i]/m60-1)
        up=(m60>m60b and m20>m60 and c[i]>m60 and m20>=ma(c,i-20,20)*1.10
            and sum(ma(c,k,5)<ma(c,k,10) for k in range(i-8,i))>=2
            and all(ma(c,k,5)>=ma(c,k,20)*.97 for k in range(i-8,i)))
        peak=max(b["high"] for b in bars[i-60:i+1]);dd=1-min(b["low"] for b in bars[i-60:i+1])/peak
        m5s=[ma(c,k,5) for k in range(i-8,i-1)]
        bottom=(dd>=.30 and all(ma(c,k,5)<ma(c,k,20) for k in range(i-8,i))
            and max(m5s)/min(m5s)-1<=.12 and m5s[-1]>=m5s[0]*.95)
        for name,ok in (("uptrend_rebreak",up),("bottom_first",bottom)):
            if ok and i-last[name]>cooldown:
                out.append((i,name,dict(info,drawdown=dd)));last[name]=i
    return out

def build_events():
    """Shared by exploratory_proof. Returns events, calendar, calendar positions and daily series by code."""
    folder=Path("research/status")
    mapping=json.loads((folder/"industry_mapping.json").read_text())
    rows,calendar,names,quality,unpaired=load()
    asof=min(END,max(calendar));pos={d:i for i,d in enumerate(calendar)}
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    for s in by.values():s.sort(key=lambda x:x["date"])
    bars=weekly(rows,calendar,asof)
    info=peer_kinds(rows,calendar,asof,mapping["membership"],bars)
    attention=attention_days(rows)
    look=earnings_lookup(dart_multi.build(dart_multi.load())[0])
    from .exploratory_user_exits import index_trend,trend_at
    trend=index_trend(rows,calendar)
    events=[]
    for code,b in bars.items():
        series=by[code];dix={x["date"]:k for k,x in enumerate(series)}
        for i,name,inf in patterns(b):
            week=b[i]["week"]
            j=bisect_right(calendar,week)
            if j>=len(calendar) or calendar[j] not in dix:continue
            k=dix[calendar[j]]
            entry=series[k]["open"]
            f=look(code.split(":")[1],week.strftime("%Y%m%d"))
            e=dict(code=code,name=names.get(code),week=str(week),pattern=name,period=period_of(week),entry_date=str(series[k]["date"]),
                surge=b[i]["turnover"],kind=info(code,week)["kind"],attention=recently_attended(attention.get(code,[]),calendar,week),
                volume_rebound=volume_rebound(b,week),earnings=classify(f),market=code.split(":")[0],
                **trend_at(trend,code.split(":")[0],week),**inf,
                outcomes={n:simulate(series,k,entry,s,pos,calendar) for n,s in STOPS.items()})
            events.append(e)
    return events,calendar,pos,by

def main():
    folder=Path("research/status")
    events,calendar,pos,by=build_events()
    cohorts=(("all",lambda e:True),("leader",lambda e:e["kind"]=="leader"),
        ("earnings_improving",lambda e:e["earnings"]=="improving"),("earnings_not_improving",lambda e:e["earnings"]=="not_improving"),
        ("leader_earnings_improving",lambda e:e["kind"]=="leader" and e["earnings"]=="improving"),
        ("leader_attention",lambda e:e["kind"]=="leader" and e["attention"]),
        ("leader_attention_earnings_improving",lambda e:e["kind"]=="leader" and e["attention"] and e["earnings"]=="improving"),
        ("long_trend_down",lambda e:e["long_trend_down"]),("long_trend_up",lambda e:not e["long_trend_down"]))
    groups=[];seq={}
    for pat in ("uptrend_rebreak","bottom_first"):
        for cname,keep in cohorts:
            for period in ("all_periods","development","validation","holdout_exposed"):
                ds=[e for e in events if e["pattern"]==pat and keep(e) and (period=="all_periods" or e["period"]==period)]
                common=[e for e in ds if all(e["outcomes"][n]["status"]=="measured" for n in STOPS)]
                groups.append(dict(pattern=pat,cohort=cname,period=period,signals=len(ds),comparable=len(common),
                    unique_stocks=len({e["code"] for e in common}),policies={n:metrics([e["outcomes"][n] for e in common]) for n in STOPS}))
            seq[f"{pat}|{cname}"]=sequential([e for e in events if e["pattern"]==pat and keep(e)],calendar,"t20_w10")
    from .price_adjustment import price_basis
    recent=[dict(name=e["name"],week=e["week"],pattern=e["pattern"],kind=e["kind"],earnings=e["earnings"],attention=e["attention"],
        w10=e["outcomes"]["t20_w10"].get("net")) for e in events if e["week"]>="2026-09-01"]
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",requested_by="owner",price_basis=price_basis(),
        signal_counts={p:sum(e["pattern"]==p for e in events) for p in ("uptrend_rebreak","bottom_first")},
        earnings_coverage={s:sum((e["earnings"] or "unknown")==s for e in events) for s in ("improving","not_improving","unknown")},
        groups=groups,sequential=seq,recent=recent[-80:],holdout_exposed=True,earnings_verified=False,
        warning="Owner-described patterns compared separately; earnings from major accounts by receipt date, unverified. Exploratory, no recommendations.")
    out=folder/"exploratory_pullback_adjusted.json"
    out.write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print("written",out,report["signal_counts"],report["earnings_coverage"])
if __name__=="__main__":main()
