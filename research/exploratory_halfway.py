"""Owner's question (2026-12-13): when a trade is at about +15% but has not yet touched +20%, was there a signal that
it would keep going (a reason to hold on)?

For each owner-pattern trade (exploratory_pullback events): the first session d, within the 30-session window, whose close
is at least +15% above the entry open while no high so far (including d) has reached +20%. Signals are read only from
data known at d's close. Outcome from d+1 to the end of the window: did the high reach +20%; did a low fall back to entry
+5% first (giveback; same-session ties count as giveback); "sell now" = d's close; "hold" = +20% if reached, else the
window's last close. Gross prices before costs. The weekly stop is not modelled here (a trade closing at +15% is above it)."""
import json
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean,median
from .exploratory_pullback import build_events

HOLD=30;MARK=.15;TARGET=.20;GIVEBACK=.05

def halfway(series,k,hold=HOLD):
    entry=series[k]["open"];n=min(len(series),k+1+hold)
    if n<k+1+hold:return None
    for d in range(k,n):
        if series[d]["high"]>=entry*(1+TARGET):return None   # sold at +20% before ever closing at +15% below it
        if series[d]["close"]>=entry*(1+MARK):break
    else:return None
    if d==n-1:return None
    x=series[d];prev=series[d-1] if d>0 else None
    base=[s["turnover"] for s in series[max(0,d-20):d]]
    signals=dict(
        fast=d-k<=5,
        volume_surge=bool(base) and mean(base)>0 and x["turnover"]>=2*mean(base),
        strong_close=x["close"]>=0.97*x["high"],
        big_day=prev is not None and x["close"]>=prev["close"]*1.08)
    reach=give=False;final=series[n-1]["close"]/entry-1
    for j in range(d+1,n):
        s=series[j]
        if s["low"]<=entry*(1+GIVEBACK):give=True
        if s["high"]>=entry*(1+TARGET):reach=True;break
    reached_first=reach and not give
    return dict(sessions_to_15=d-k,signals=signals,reach20=reach,giveback_first=give,reach20_first=reached_first,
        sell_now=x["close"]/entry-1,hold=TARGET if reach else final)

def summarize(rows):
    if not rows:return dict(n=0)
    return dict(n=len(rows),reach20=mean(r["reach20"] for r in rows),reach20_before_giveback=mean(r["reach20_first"] for r in rows),
        giveback_first=mean(r["giveback_first"] for r in rows),sell_now_mean=mean(r["sell_now"] for r in rows),
        hold_mean=mean(r["hold"] for r in rows),hold_median=median(r["hold"] for r in rows))

SIGNALS=("fast","volume_surge","strong_close","big_day")
EVENT_SIGNALS=(("leader",lambda e:e["kind"]=="leader"),("attention",lambda e:bool(e["attention"])),
    ("earnings_improving",lambda e:e["earnings"]=="improving"),("market_up",lambda e:e.get("index_above_ma20") is True))

def compare(rows):
    out=dict(all=summarize([r for _,r in rows]))
    for s in SIGNALS:
        out[s]=dict(yes=summarize([r for _,r in rows if r["signals"][s]]),no=summarize([r for _,r in rows if not r["signals"][s]]))
    for name,f in EVENT_SIGNALS:
        out[name]=dict(yes=summarize([r for e,r in rows if f(e)]),no=summarize([r for e,r in rows if not f(e)]))
    return out

def main():
    events,calendar,pos,by=build_events()
    rows=[]
    for e in events:
        if e["pattern"]!="uptrend_rebreak":continue
        s=by[e["code"]];k={x["date"]:i for i,x in enumerate(s)}[date.fromisoformat(e["entry_date"])]
        h=halfway(s,k)
        if h:rows.append((e,h))
    la=[(e,r) for e,r in rows if e["kind"]=="leader" and e["attention"]]
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",pattern="uptrend_rebreak",
        mark=MARK,target=TARGET,giveback=GIVEBACK,hold_sessions=HOLD,
        uptrend_rebreak=compare(rows),leader_attention=compare(la),
        by_year={y:summarize([r for e,r in rows if e["entry_date"][:4]==y]) for y in sorted({e["entry_date"][:4] for e,_ in rows})},
        warning="Gross prices before costs; same-session order unknown (giveback counted first). Signals chosen before results "
                "but compared many ways at once; exploratory only.")
    Path("research/status/exploratory_halfway_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(report["uptrend_rebreak"],ensure_ascii=False,default=str)[:3000])
if __name__=="__main__":main()
