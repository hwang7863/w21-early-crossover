"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-18): the owner's hypothesis as he stated it on 2026-12-18 (OWNER_HYPOTHESIS.md):
"2-가라앉음에서 30% 정도도 나쁘지 않아" and, asked whether that means 30% off the first rise's peak (deeper allowed) or
giving back only 30% of the rise: "가" (off the peak, deeper allowed). Buy point: "57,300에 가깝지" = the first big
breakout week of 한국피아이엠 (11/23 week), not the later cross week. Weekly bars, week i = breakout:
  ①② rise then settle: some peak week p in i-26..i-2 with peak/(lowest low of weeks p-12..p) - 1 >= 40%, and the lowest
        low of weeks p+1..i-1 at least 30% below that peak (no lower limit)
  ③ quiet    : mean turnover of weeks i-4..i-1 <= mean turnover of weeks i-26..i-1
  ④ breakout : close(i) > highest high of weeks i-4..i-1, and turnover(i) >= 3 x mean turnover of weeks i-4..i-1
  A (judged) : entry next open after week i.
Reported only: A_plain (④ alone); B = the owner's chart cross ("분홍(5)이 파랑(10) 노랑(20) 뚫고 초록(60)도 뚫으러"):
first week j in i..i+3 where the 5-week line rises above both the 10- and 20-week lines while still below the 60-week
line, entry next open after j; B_plain likewise without ①②③.
Sample/outcomes = exploratory_discovery.sample (liquid common shares, +20% / weekly -10% / 30 sessions, excess vs all
samples entering that day). A passes if in BOTH windows n >= 30, mean net > 0, mean excess > 0, week-block p < 0.05."""
import json
from collections import defaultdict
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc

RISE=.40;DROP=.30;VOL_X=3.0

def _ma(c,k,n):return sum(c[k-n+1:k+1])/n if k>=n-1 else None

def breakout(b,i,vol_x=None):
    if i<4:return False
    t=[x["turnover"] for x in b];m4=mean(t[i-4:i])
    return b[i]["close"]>max(x["high"] for x in b[i-4:i]) and m4>0 and t[i]>=(vol_x or VOL_X)*m4

def setup(b,i):
    """①②③ before week i; returns the first qualifying peak or None."""
    if i<54:return None
    t=[x["turnover"] for x in b]
    if mean(t[i-4:i])>mean(t[i-26:i]):return None
    for p in range(i-26,i-1):
        peak=b[p]["high"];base=min(x["low"] for x in b[p-12:p+1]);settle=min(x["low"] for x in b[p+1:i])
        if base and peak/base-1>=RISE and settle<=peak*(1-DROP):
            return dict(peak_week=str(b[p]["week"]),rise=peak/base-1,drop=1-settle/peak)
    return None

def cross_week(b,i):
    c=[x["close"] for x in b]
    above=lambda k:_ma(c,k,20) is not None and _ma(c,k,5)>_ma(c,k,10) and _ma(c,k,5)>_ma(c,k,20)
    for j in range(i,min(i+4,len(b))):
        if above(j) and not above(j-1):
            m60=_ma(c,j,60);return j if m60 is not None and _ma(c,j,5)<m60 else None
    return None

def tags(b,vol_x=None):
    """{week: set of tags} for one stock's contiguous weekly bars."""
    out=defaultdict(set)
    for i in range(54,len(b)):
        if any((b[k]["week"]-b[k-1]["week"]).days!=7 for k in range(i-53,i+1)):continue
        if not breakout(b,i,vol_x):continue
        s=setup(b,i);out[str(b[i]["week"])].add("A_plain")
        if s:out[str(b[i]["week"])].add("A")
        j=cross_week(b,i)
        if j is not None and all((b[k]["week"]-b[k-1]["week"]).days==7 for k in range(i+1,j+1)):
            out[str(b[j]["week"])].add("B_plain")
            if s:out[str(b[j]["week"])].add("B")
    return out

COHORTS=("all","A","B","A_plain","B_plain")

def stats(rows):
    if not rows:return dict(n=0)
    p,weeks=dsc.block_p(rows);yrs=defaultdict(list)
    for r in rows:yrs[r["entry"][:4]].append(r)
    return dict(n=len(rows),weeks=weeks,mean_net=mean(r["net"] for r in rows),mean_excess=mean(r["excess"] for r in rows),
        hit_rate=sum(r["net"]>0 for r in rows)/len(rows),target_rate=sum(r["net"]>=.19 for r in rows)/len(rows),p_block=p,
        by_year={y:dict(n=len(v),mean_net=mean(r["net"] for r in v)) for y,v in sorted(yrs.items())})

def window(rows,calendar,names,first,last):
    from .weekly import weekly
    bars=weekly(rows,calendar,max(calendar));tg={c:tags(b) for c,b in bars.items()};del bars
    groups=defaultdict(list)
    for r in dsc.sample(rows,calendar,names,first,last):
        groups["all"].append(r)
        for t in tg.get(r["code"],{}).get(r["week"],()):groups[t].append(r)
    out={k:stats(groups[k]) for k in COHORTS}
    for k in ("A","B"):out[k]["examples"]=[dict(name=r["name"],week=r["week"],net=round(r["net"],3)) for r in sorted(groups[k],key=lambda r:r["week"])[-12:]]
    return out

def latest_scan(rows,calendar,names):
    from .weekly import weekly
    bars=weekly(rows,calendar,max(calendar));hits=[]
    lw=max(str(b[-1]["week"]) for b in bars.values() if b);cut=str(date.fromisoformat(lw)-timedelta(days=21))
    for c,b in bars.items():
        if not c.split(":")[1].endswith("0"):continue
        for w,t in tags(b).items():
            if w>=cut and t&{"A","B"}:
                hits.append(dict(code=c,name=names.get(c),week=w,tags=sorted(t)))
    return dict(latest_week=lw,recent_signals=sorted(hits,key=lambda h:(h["week"],h["name"] or "")))

def main():
    from .unseen_test import window_loader,SIGNAL_END
    from . import exploratory_events as ev
    ev.START,ev.END,ev.LAST=date(2024,6,1),date.today(),date.today()
    b=ev.load(adjusted=False);latest=latest_scan(b[0],b[1],b[2]);del b
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();res={"2022-08..2026-11":window(b[0],b[1],b[2],"2022-08-01","2026-11-30")};del b
    a=window_loader()();res["2020-04..2022-07"]=window(a[0],a[1],a[2],"2020-04-01",SIGNAL_END);del a
    ok=lambda s:bool(s.get("n",0)>=30 and s["mean_net"]>0 and s["mean_excess"]>0 and s["p_block"]<.05)
    verdict={k:all(ok(w[k]) for w in res.values()) for k in ("A","B","A_plain","B_plain")}
    Path("research/status/exploratory_owner_v3_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered",judged="A",passes=verdict["A"],verdict_all=verdict,windows=res,latest=latest,
        warning="Only A is judged; B and plain versions reported. Latest signals use raw prices and are unproven. Not a recommendation."),
        ensure_ascii=False,default=str,indent=1)+"\n")
    print(verdict,json.dumps({w:{k:{x:v[k].get(x) for x in ("n","mean_net","mean_excess","p_block")} for k in COHORTS} for w,v in res.items()},default=str))
    print(json.dumps(latest,ensure_ascii=False)[:3000])
if __name__=="__main__":main()
