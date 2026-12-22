"""소급 기록 (owner 2026-12-22 "hw520은 내가널 만들기시작한날부터해"): the HW520 / Minervini breakout / hw_cross_bo rules,
exactly as forward_log.minervini_signals, re-run on each completed week from the lab start (forward_log.START 2026-12-11)
to the week before official logging (MINERVINI_START). The rule was named on 2026-12-22, after these weeks, so this list is
kept apart from the official forward log and its scorecard. Each week uses only data up to that Friday; entry = next
session open; then mark-to-market to the latest data (same +20% / weekly -10% / 30-session exits). Raw prices."""
import json
from collections import defaultdict
from datetime import datetime,timezone,timedelta,date
from pathlib import Path
from . import forward_log as fl
from .live_scan import load_recent
from .weekly import weekly,week_end
from .exploratory_breakout import simulate,COST

def mark(s,calendar,entry_date):
    """Return (entry, latest close, result %, +20% date, exit) from the next-open entry, using the house exits."""
    pos={d:i for i,d in enumerate(calendar)}
    s=[dict(x,open=float(x["open"]),high=float(x["high"]),low=float(x["low"]),close=float(x["close"])) for x in s]
    k=next((i for i,x in enumerate(s) if x["date"]>=entry_date),None)
    if k is None:return None
    e=float(s[k]["open"]);o=simulate(s,k,e,("weekly",.10),pos,calendar)
    tp=e*1.2/(1-COST);hit=next((str(x["date"]) for x in s[k:] if x["high"]>=tp),None)
    last=float(s[-1]["close"])
    res=dict(entry_date=str(s[k]["date"]),entry_price=e,last_close=last,open_pct=round((last/e*(1-COST)-1)*100,1),
             max_pct=round((max(x["high"] for x in s[k:])/e-1)*100,1),min_pct=round((min(x["low"] for x in s[k:])/e-1)*100,1),hit20_date=hit)
    if o["status"]=="measured":res.update(closed=True,result_pct=round(o["net"]*100,1),exit_reason=o["reason"])
    else:res.update(closed=False,result_pct=res["open_pct"])
    a=simulate(s,k,e,("weekly",.15),pos,calendar,target=.05)   # comparison exits +5% / weekly -15% / 30 (owner 2026-12-22)
    res["alt_5_15_30"]=dict(closed=True,result_pct=round(a["net"]*100,1),exit_reason=a["reason"]) if a["status"]=="measured" else dict(closed=False,result_pct=res["open_pct"])
    return res

def main():
    rows,calendar,names,asof,counts,quality=load_recent(weeks=130)
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    for v in by.values():v.sort(key=lambda x:x["date"])
    start=date.fromisoformat(fl.START);official=date.fromisoformat(fl.MINERVINI_START)
    weeks=[];w=week_end(start)
    while w<official and w<=asof:weeks.append(w);w+=timedelta(days=7)
    keep=fl.MINERVINI_START;fl.MINERVINI_START="0000";out=[]
    try:
        for w in weeks:
            past=[x for x in rows if x["date"]<=w];pby=defaultdict(list)
            for x in past:pby[x["code"]].append(x)
            bars=weekly(past,[d for d in calendar if d<=w],w)
            for sgn in fl.minervini_signals(bars,pby,names,w,lambda c,ww:{}):
                nxt=next((d for d in calendar if d>w),None)
                m=mark(by[sgn["code"]],calendar,nxt) if nxt else None
                out.append(dict(sgn,**(m or dict(entry_date=None))))
    finally:fl.MINERVINI_START=keep
    summ={}
    for rule in ("hw520","minervini_breakout","hw_cross_bo"):
        v=[x for x in out if x["rule"]==rule and x.get("entry_date")]
        summ[rule]=dict(n=len(v),mean_pct=round(sum(x["result_pct"] for x in v)/len(v),2) if v else None,hit20=sum(bool(x["hit20_date"]) for x in v),
            alt_5_15_30_mean_pct=round(sum(x["alt_5_15_30"]["result_pct"] for x in v)/len(v),2) if v else None,
            alt_5_15_30_wins=sum(x["alt_5_15_30"]["result_pct"]>0 for x in v))
    Path("research/status/hw520_backfill.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        data_through=str(asof),weeks=[str(w) for w in weeks],summary=summ,signals=out,
        note="소급 기록: rule named 2026-12-22 after these weeks; not part of the official forward log or scorecard."),ensure_ascii=False,indent=1,default=str)+"\n")
    print(summ)
if __name__=="__main__":main()
