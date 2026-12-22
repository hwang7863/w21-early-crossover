"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-22): owner "확상승 하고 거리라인이 좀 있으면서 살짝 그 다음날 좀 떨어지고 있으면
그때 들어가는 방식" and, asked what 거리라인 means, "2" (= 거래량/거래대금이 평소보다 많이 터짐).
Event day D (adjusted daily prices): close >= 1.08 x previous close, turnover >= 3 x the average of the previous 20 sessions,
20-session average turnover >= 30억 before D, common share, owner price rule on D (raw close >= 3,000 won, cap >= 1,000억).
One event per stock per 20 sessions. Cohort TREND: on D close > 150-day average, 150-day average > its value 20 sessions ago,
50-day average > 150-day average (a daily Minervini-style uptrend; the weekly HW520 itself is too rare for daily events).
Entries: OPEN = D+1 open (current house style). DIP_k (k = 2, 3, 5%): limit buy at close_D x (1-k) on D+1..D+3; filled at the
first day whose low reaches it, at min(open, limit); not filled -> no trade (cash, 0%).
Exits: house (+20% / weekly close -10% sold next open / 30 sessions, 0.5% cost) from the fill day.
Measured per signal (missed = 0%) and per filled trade; fill rate; and the OPEN result of signals DIP_k missed.
PASS for DIP_k (cohorts ALL and TREND judged separately): per-signal mean > OPEN's in both 2020-04..2022-07 and
2022-08..2026-11, and 2022-26 week-block bootstrap P(paired diff <= 0) < 0.05/3 (연구 기준) or <= 0.019 (사장님 기준)."""
import json
from collections import defaultdict
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean
from .exploratory_breakout import simulate
from .exploratory_albatross import block_p
from .exploratory_fair import common_share,LIQ
from .weekly import week_end

RISE=.08;VOLX=3.0;COOL=20;DIPS=(.02,.03,.05);WAIT=3

def ma(c,i,n):return sum(c[i-n+1:i+1])/n if i>=n-1 else None

def events(s,gate):
    """s: one stock's daily rows sorted. Yields (i, trend) for event days."""
    c=[float(x["close"]) for x in s];t=[float(x["turnover"]) for x in s];last=-10**9
    for i in range(170,len(s)-1):
        if i-last<COOL:continue
        avg=sum(t[i-20:i])/20
        if not(c[i]>=c[i-1]*(1+RISE) and avg>=LIQ and t[i]>=VOLX*avg and (s[i]["code"],str(s[i]["date"])) in gate):continue
        m150,m150p,m50=ma(c,i,150),ma(c,i-20,150),ma(c,i,50)
        last=i;yield i,bool(m150 and m150p and m50 and c[i]>m150 and m150>m150p and m50>m150)

def fill(s,i,k):
    lim=float(s[i]["close"])*(1-k)
    for j in range(i+1,min(i+1+WAIT,len(s))):
        if float(s[j]["low"])<=lim:return j,min(float(s[j]["open"]),lim)
    return None

def collect(rows,calendar,names,first,last,gate):
    pos={d:i for i,d in enumerate(calendar)};by=defaultdict(list);out=[]
    for x in rows:by[x["code"]].append(x)
    for code,s in by.items():
        if not common_share(code,names.get(code)):continue
        s.sort(key=lambda x:x["date"])
        s=[dict(x,open=float(x["open"]),high=float(x["high"]),low=float(x["low"]),close=float(x["close"])) for x in s]
        for i,trend in events(s,gate):
            d=str(s[i]["date"])
            if not(first<=d<=last):continue
            if pos.get(s[i+1]["date"])!=pos.get(s[i]["date"])+1:continue
            o=simulate(s,i+1,s[i+1]["open"],("weekly",.10),pos,calendar)
            if o["status"]!="measured":continue
            r=dict(code=code,name=names.get(code),date=d,week=str(week_end(s[i]["date"])),trend=trend,open=o["net"])
            ok=True
            for k in DIPS:
                f=fill(s,i,k);key=f"dip{int(k*100)}"
                if f is None:r[key]=None;continue
                od=simulate(s,f[0],f[1],("weekly",.10),pos,calendar)
                if od["status"]!="measured":ok=False;break
                r[key]=od["net"]
            if ok:out.append(r)
    return out

def summarize(v):
    if not v:return dict(n=0)
    res=dict(n=len(v),open=dict(mean=mean(r["open"] for r in v),win=sum(r["open"]>0 for r in v)/len(v),hit20=sum(r["open"]>=.19 for r in v)/len(v)))
    for k in DIPS:
        key=f"dip{int(k*100)}";f=[r for r in v if r[key] is not None];miss=[r for r in v if r[key] is None]
        res[key]=dict(fill_rate=len(f)/len(v),per_signal=mean((r[key] or 0) for r in v),
            per_trade=mean(r[key] for r in f) if f else None,win=sum(r[key]>0 for r in f)/len(f) if f else None,
            hit20=sum(r[key]>=.19 for r in f)/len(f) if f else None,missed_open_mean=mean(r["open"] for r in miss) if miss else None,
            missed_hit20=sum(r["open"]>=.19 for r in miss)/len(miss) if miss else None,
            p_paired=block_p([(r["week"],(r[key] or 0)-r["open"]) for r in v]))
    return res

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load
    res={}
    a=window_loader()();v=collect(a[0],a[1],a[2],"2020-04-01",SIGNAL_END,flt.GATE);del a
    res["2020-22"]={"ALL":summarize(v),"TREND":summarize([r for r in v if r["trend"]])};del v
    flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();v=collect(b[0],b[1],b[2],"2022-08-01","2026-11-30",flt.GATE);del b
    res["2022-26"]={"ALL":summarize(v),"TREND":summarize([r for r in v if r["trend"]])}
    verdict={}
    for c in ("ALL","TREND"):
        for k in DIPS:
            key=f"dip{int(k*100)}";a_,b_=res["2020-22"][c],res["2022-26"][c]
            if not a_.get("n") or not b_.get("n"):verdict[f"{c}_{key}"]=None;continue
            base=a_[key]["per_signal"]>a_["open"]["mean"] and b_[key]["per_signal"]>b_["open"]["mean"];p=b_[key]["p_paired"]
            verdict[f"{c}_{key}"]=dict(research=bool(base and p<.05/3),owner=bool(base and p<=.019))
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",requested_by="owner",
        results=res,verdict=verdict,warning="Daily events on adjusted prices; owner price rule on the event day. Not a recommendation.")
    Path("research/status/exploratory_dip_entry.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(verdict)
if __name__=="__main__":main()
