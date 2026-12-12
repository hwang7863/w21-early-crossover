"""Owner entry rule (2026-12-11): buy the breakout from a flat bottom box on a turnover surge,
before the weekly golden cross is confirmed.

Box: the 12 sessions before the trigger day (fitted to the two owner examples), high/low range <= 45%, and the box low at least 30% below
the highest high of the prior 300 sessions (a real bottom). Trigger day t: high above the box high and
turnover >= 3x the 20-session average before t. Entry limit = box high x 1.10 (owner examples: +9%, +10.5%).
  intraday  : fill on t (or one of the next 4 sessions) at max(open, limit) once the high reaches the limit.
              Uses day t's full turnover, which is only partly visible intraday (mild look-ahead).
  confirmed : t must also close above the box high; fill from t+1 on the same terms (no look-ahead).
Exits start the session after entry: +20% target (gaps fill at the open), max 30 sessions, stops none /
daily -5% / weekly close -7% / weekly close -10% (executed next open). Cost 0.5% round trip.
One trigger per stock per 20 sessions. Exploratory; owner-described, compared separately.
"""
import json
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime,timezone,timedelta,date
from pathlib import Path
from statistics import mean
from .exploratory_events import load,END
from .exploratory_exits import period_of,metrics
from .exploratory_user_exits import index_trend,trend_at
from .exploratory_leaders import attention_days,peer_kinds,volume_rebound
from .weekly import weekly,week_end

BOX=12;RANGE=.45;BOTTOM=.30;LOOKBACK=300;SURGE=3.0;LIMIT=1.10;WINDOW=5;COOLDOWN=20;HOLD=30;COST=.005
STOPS={"t20_nostop":None,"t20_s5":("daily",.05),"t20_w5":("weekly",.05),"t20_w7":("weekly",.07),"t20_w10":("weekly",.10)}
MODES=("intraday","confirmed","confirmed_l105","confirmed_l103")
LIMITS={"intraday":LIMIT,"confirmed":LIMIT,"confirmed_l105":1.05,"confirmed_l103":1.03}
FIRST="2021-12-01"

def triggers(series,first=FIRST,box=BOX,surge=SURGE):
    """series: one stock's daily bars sorted by date (consecutive listed sessions). Yields trigger dicts."""
    last=-999
    for t in range(max(box,20),len(series)):
        d=series[t]
        if str(d["date"])<first or t-last<COOLDOWN:continue
        window=series[t-box:t]
        hi=max(x["high"] for x in window);lo=min(x["low"] for x in window)
        if hi/lo-1>RANGE or d["high"]<=hi:continue
        past=series[max(0,t-LOOKBACK):t]
        if lo>max(x["high"] for x in past)*(1-BOTTOM):continue
        base=mean(x["turnover"] for x in series[t-20:t])
        if base<=0 or d["turnover"]<surge*base:continue
        last=t
        yield dict(index=t,box_high=hi,box_low=lo,surge=d["turnover"]/base,closed_above=d["close"]>hi,
                   drawdown=1-lo/max(x["high"] for x in past))

def fill(series,start,limit):
    for k in range(start,min(start+WINDOW,len(series))):
        x=series[k]
        if x["high"]>=limit:return k,max(x["open"],limit)
    return None,None

def simulate(series,k,entry,stop,calendar_pos,calendar,target=.20):
    """Exit path after entry on series[k] at price entry. calendar_pos maps date -> calendar index."""
    tp=entry*(1+target)/(1-COST);pending=False
    sl=entry*(1-stop[1])/(1-COST) if stop and stop[0]=="daily" else None
    def done(j,price,reason):
        return dict(status="measured",sessions=j-k,net=price/entry*(1-COST)-1,reason=reason,ambiguous=False)
    # the entry day's own weekly close can arm a weekly stop
    def week_close_check(j):
        x=series[j];i=calendar_pos[x["date"]]
        nxt=calendar[i+1] if i+1<len(calendar) else None
        return (nxt is None or week_end(nxt)!=week_end(x["date"])) and stop and stop[0]=="weekly" and x["close"]<=entry*(1-stop[1])
    pending=week_close_check(k)
    for j in range(k+1,min(k+1+HOLD,len(series))):
        x=series[j]
        if calendar_pos.get(x["date"])!=calendar_pos.get(series[j-1]["date"])+1:return dict(status="unresolved_gap")
        if pending:return done(j,x["open"],"target_gap" if x["open"]>=tp else "weekly_stop")
        if sl and x["open"]<=sl:return done(j,x["open"],"stop_gap")
        if x["open"]>=tp:return done(j,x["open"],"target_gap")
        if sl and x["low"]<=sl:return done(j,sl,"stop")
        if x["high"]>=tp:return done(j,tp,"target")
        if j==k+HOLD:return done(j,x["close"],"time")
        pending=week_close_check(j)
    return dict(status="incomplete_horizon")

COHORTS=(("all",lambda e:True),("leader",lambda e:e["kind"]=="leader"),("attention_prior",lambda e:e["attention"]),
 ("surge5x",lambda e:e["surge"]>=5),("leader_attention",lambda e:e["kind"]=="leader" and e["attention"]),
 ("index_up",lambda e:e["index_above_ma100"] is True),
 ("weekly_shape",lambda e:e["weekly_shape"] is True),
 ("weekly_shape_leader",lambda e:e["weekly_shape"] is True and e["kind"]=="leader"),
 ("weekly_shape_leader_volume",lambda e:e["weekly_shape"] is True and e["kind"]=="leader" and e["volume_rebound"]),
 ("weekly_shape_attention",lambda e:e["weekly_shape"] is True and e["attention"]),
 ("bottom_shape",lambda e:e["bottom_shape"] is True),
 ("bottom_shape_attention",lambda e:e["bottom_shape"] is True and e["attention"]))

def shape_at(b,week):
    """Owner's weekly picture at the last completed week before the breakout: 5w line flat at the bottom
    (weeks i-8..i-2 within a 12% band, decline over), gap to the 20w line narrowing for 3 weeks, and the 5w
    line within 3% of (or above) the 10w line. Uses completed weeks only."""
    idx={x["week"]:k for k,x in enumerate(b)};i=idx.get(week)
    if i is None or i<28:return None
    if any((b[k]["week"]-b[k-1]["week"]).days!=7 for k in range(i-27,i+1)):return None
    c=[x["close"] for x in b]
    ma=lambda k,n:sum(c[k-n+1:k+1])/n
    m5=[ma(k,5) for k in range(i-8,i+1)];g=[ma(k,5)/ma(k,20)-1 for k in range(i-2,i+1)]
    flat=max(m5[:7])/min(m5[:7])-1<=.12 and m5[6]>=m5[0]*.95
    return flat and g[0]<g[1]<g[2] and m5[-1]>=ma(i,10)*.97

def bottom_shape_at(b,week):
    """Owner correction (2026-12-12, after 비나텍 was flagged): the flat 5w line must be AT THE BOTTOM, i.e. below the
    20w line in every week from i-8 to i-1, not a plateau after an earlier rise. Same flat / narrowing / near-10w
    test as shape_at. Completed weeks only."""
    r=shape_at(b,week)
    if not r:return r
    idx={x["week"]:k for k,x in enumerate(b)};i=idx[week]
    c=[x["close"] for x in b];ma=lambda k,n:sum(c[k-n+1:k+1])/n
    return all(ma(k,5)<ma(k,20) for k in range(i-8,i))

def sequential(events,calendar,policy="t20_w10",capital=1.0):
    """One position at a time, all capital, in entry-date order; a signal is taken only when no position is
    open on its entry date. Same-day ties go to the larger turnover surge (known at the signal). Returns
    compounded growth per calendar year and overall. Exploratory; ignores slippage beyond the 0.5% cost."""
    pos={d:i for i,d in enumerate(calendar)}
    ds=sorted((e for e in events if e["outcomes"][policy]["status"]=="measured"),key=lambda e:(e["entry_date"],-e["surge"]))
    free_from=-1;trades=[];equity=capital;peak=capital;mdd=0
    for e in ds:
        i=pos.get(date.fromisoformat(e["entry_date"]))
        if i is None or i<=free_from:continue
        o=e["outcomes"][policy];free_from=i+o["sessions"]
        equity*=1+o["net"];peak=max(peak,equity);mdd=max(mdd,1-equity/peak)
        trades.append(dict(year=e["entry_date"][:4],net=o["net"],name=e["name"],entry_date=e["entry_date"]))
    years={}
    for t in trades:
        y=years.setdefault(t["year"],dict(trades=0,growth=1.0,targets=0))
        y["trades"]+=1;y["growth"]*=1+t["net"];y["targets"]+=t["net"]>=.19
    return dict(policy=policy,trades=len(trades),final_multiple=equity/capital,max_drawdown=mdd,years=years,last_trades=trades[-15:])

def summarize(events):
    out=[]
    for mode in MODES:
        for name,keep in COHORTS:
            for period in ("all_periods","development","validation","holdout_exposed"):
                ds=[e for e in events if e["mode"]==mode and keep(e) and (period=="all_periods" or e["period"]==period)]
                common=[e for e in ds if all(e["outcomes"][n]["status"]=="measured" for n in STOPS)]
                out.append(dict(mode=mode,cohort=name,period=period,signals=len(ds),comparable=len(common),unique_stocks=len({e["code"] for e in common}),
                    mean_entry_vs_box=mean(e["entry"]/e["box_high"]-1 for e in common) if common else None,
                    policies={n:metrics([e["outcomes"][n] for e in common]) for n in STOPS}))
    return out

def main():
    folder=Path("research/status")
    mapping=json.loads((folder/"industry_mapping.json").read_text())
    rows,calendar,names,quality,unpaired=load()
    asof=min(END,max(calendar))
    pos={d:i for i,d in enumerate(calendar)}
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    bars=weekly(rows,calendar,asof)
    info=peer_kinds(rows,calendar,asof,mapping["membership"],bars)
    attention=attention_days(rows);trend=index_trend(rows,calendar)
    events=[];examples=[]
    for code,series in by.items():
        series.sort(key=lambda x:x["date"])
        att=attention.get(code,[])
        for trig in triggers(series):
            t=trig["index"];day=series[t]["date"]
            prev_week=week_end(day)-timedelta(days=7)
            i=pos[day];window_start=calendar[max(0,i-20)]
            j=bisect_right(att,calendar[i-1]) if i>0 else 0
            base=dict(code=code,name=names.get(code),date=str(day),period=period_of(day),**{k:v for k,v in trig.items() if k!="index"},
                kind=info(code,prev_week)["kind"],weekly_shape=shape_at(bars.get(code,[]),prev_week),
                bottom_shape=bottom_shape_at(bars.get(code,[]),prev_week),
                volume_rebound=volume_rebound(bars.get(code,[]),prev_week),attention=j>0 and att[j-1]>=window_start,**trend_at(trend,code.split(":")[0],calendar[i-1]))
            conf=t+1 if trig["closed_above"] else None
            for mode,start in (("intraday",t),("confirmed",conf),("confirmed_l105",conf),("confirmed_l103",conf)):
                if start is None:continue
                limit=trig["box_high"]*LIMITS[mode]
                k,entry=fill(series,start,limit)
                if k is None:continue
                e=dict(base,mode=mode,entry=entry,entry_date=str(series[k]["date"]),
                    outcomes={n:simulate(series,k,entry,s,pos,calendar) for n,s in STOPS.items()})
                events.append(e)
    from .price_adjustment import price_basis
    recent=[dict(code=e["code"],name=e["name"],date=e["date"],entry_date=e["entry_date"],entry=e["entry"],box_high=e["box_high"],surge=round(e["surge"],1),kind=e["kind"],weekly_shape=e["weekly_shape"],
        nostop=e["outcomes"]["t20_nostop"].get("net"),w10=e["outcomes"]["t20_w10"].get("net")) for e in events if e["mode"]=="intraday" and (e["date"]>="2026-09-01" or e["weekly_shape"])]
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",requested_by="owner",price_basis=price_basis(),
        parameters=dict(box_sessions=BOX,max_box_range=RANGE,min_bottom_drawdown=BOTTOM,surge=SURGE,limit=LIMIT,fill_window=WINDOW,cooldown=COOLDOWN,hold=HOLD,cost=COST),
        signal_counts={m:sum(e["mode"]==m for e in events) for m in MODES},groups=summarize(events),
        sequential={f"{m}|{c}|{p}":sequential([e for e in events if e["mode"]==m and keep(e)],calendar,p)
            for m in MODES for c,keep in COHORTS if c in ("all","weekly_shape","weekly_shape_attention","bottom_shape","bottom_shape_attention")
            for p in ("t20_w5","t20_w7","t20_w10")},recent_intraday_examples=recent[-200:],
        holdout_exposed=True,earnings_verified=False,sector_verified=False,
        warning="Owner-described breakout entry, compared separately. intraday mode uses the trigger day's full turnover (mild look-ahead); confirmed mode does not. Events overlap. Exploratory only, no recommendations.")
    out=folder/("exploratory_breakout_adjusted.json" if price_basis()=="adjusted" else "exploratory_breakout.json")
    out.write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print("written",out,report["signal_counts"])
if __name__=="__main__":main()
