"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-18): owner's new idea, his words: "실적이 좋아지는 거야. 그리고 거래 대금이
뜬 거지. 5일선이 바닥에서 뚫을 준비를 하고 있는 거지." Asked, he chose: the 5 line = WEEKLY 5-week line about to break the
10- and 20-week lines ("나"); earnings = operating profit up year over year OR turned to profit ("다").
Weekly week i (entry next session's open; outcomes from exploratory_discovery.sample):
  bottom   : the lowest low of the 26 weeks up to i lies in weeks i-8..i
  ready    : 5-week line rising (ma5(i) > ma5(i-1)), still under the higher of the 10/20-week lines, within 10% of it (set so the owner's model case, 한국피아이엠 12/04 week, counts; before any run)
  volume   : some week k in i-3..i with turnover(k) >= 3x the mean of weeks k-4..k-1 (1.5x if the stock is in that
             week's top 200 by 26-week mean turnover; both multipliers frozen earlier today)
  earnings : latest standalone quarter known by week i's Friday (dart_multi, consolidated first, quarter ended within
             200 days): operating profit up year over year, or turned positive year over year or quarter over quarter.
             Unknown counts as not improving.
Judged: bottom & ready & volume & earnings. Passes if in BOTH windows n >= 30, mean net > 0, mean excess > 0, week-block
p < 0.05. Reported only: the technical part without earnings, and technical part with earnings not improving."""
import json
from collections import defaultdict
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_owner_v3 as v3
from .exploratory_owner_large import large_set

NEAR=.10;VOL_SMALL=3.0;VOL_LARGE=1.5;OUT="research/status/exploratory_owner_earn_adjusted.json"

def _ma(c,k,n):return sum(c[k-n+1:k+1])/n if k>=n-1 else None

MODE="ready"   # "cross": golden cross week instead of "about to cross" (exploratory_owner_gc)

def technical(b,i,large_weeks=frozenset(),mode=None):
    """bottom & ready (or cross) & volume at week i (large_weeks: weeks, as str, in which this stock was large)."""
    mode=mode or MODE
    n=60 if mode=="cross" else 30
    if i<n or any((b[k]["week"]-b[k-1]["week"]).days!=7 for k in range(i-n+1,i+1)):return False
    lo=min(range(i-25,i+1),key=lambda k:b[k]["low"])
    if lo<i-8:return False
    c=[x["close"] for x in b];m5,p5=_ma(c,i,5),_ma(c,i-1,5);top=max(_ma(c,i,10),_ma(c,i,20))
    if mode=="cross":
        ptop=max(_ma(c,i-1,10),_ma(c,i-1,20));m60=_ma(c,i,60)
        if not(m5>top and p5<=ptop and m60 is not None and m5<m60):return False
    elif not(m5>p5 and top*(1-NEAR)<=m5<top):return False
    t=[x["turnover"] for x in b]
    for k in range(i-3,i+1):
        m4=mean(t[k-4:k]);x=VOL_LARGE if str(b[k]["week"]) in large_weeks else VOL_SMALL
        if m4>0 and t[k]>=x*m4:return True
    return False

def earn_of(look,code,week):
    """dart_multi records use the bare 6-digit code; week 'YYYY-MM-DD' -> asof 'YYYYMMDD'."""
    return improving(look(code.split(":")[-1],week.replace("-","")))

def improving(f):
    if f is None:return False
    g=f.get("operating_growth_yoy")
    return bool((g is not None and g>0) or f.get("turnaround_yoy") or f.get("turnaround_qoq"))

def window(rows,calendar,names,first,last,look):
    from .weekly import weekly
    from .exploratory_fair import common_share
    bars={c:b for c,b in weekly(rows,calendar,max(calendar)).items() if common_share(c,names.get(c))}
    big=large_set(bars);bigw=defaultdict(set)
    for w,cs in big.items():
        for c in cs:bigw[c].add(w)
    tech={c:{str(b[i]["week"]) for i in range(len(b)) if technical(b,i,bigw[c])} for c,b in bars.items()};del bars
    groups=defaultdict(list)
    for r in dsc.sample(rows,calendar,names,first,last):
        groups["all"].append(r)
        if r["week"] not in tech.get(r["code"],()):continue
        groups["technical"].append(r)
        ok=earn_of(look,r["code"],r["week"])
        groups["judged" if ok else "technical_not_improving"].append(r)
    out={k:v3.stats(groups[k]) for k in ("all","technical","judged","technical_not_improving")}
    out["judged"]["examples"]=[dict(name=r["name"],week=r["week"],net=round(r["net"],3)) for r in sorted(groups["judged"],key=lambda r:r["week"])[-15:]]
    return out

def latest_scan(rows,calendar,names,look):
    from .weekly import weekly
    from .exploratory_fair import common_share
    bars={c:b for c,b in weekly(rows,calendar,max(calendar)).items() if common_share(c,names.get(c))}
    big=large_set(bars);bigw=defaultdict(set)
    for w,cs in big.items():
        for c in cs:bigw[c].add(w)
    lw=max(str(b[-1]["week"]) for b in bars.values() if b);cut=str(date.fromisoformat(lw)-timedelta(days=14));hits=[]
    for c,b in bars.items():
        for i in range(max(0,len(b)-3),len(b)):
            w=str(b[i]["week"])
            if w>=cut and technical(b,i,bigw[c]):hits.append(dict(code=c,name=names.get(c),week=w,earnings_improving=earn_of(look,c,w)))
    return dict(latest_week=lw,recent_signals=sorted(hits,key=lambda h:(h["week"],not h["earnings_improving"])))

def main():
    from .unseen_test import window_loader,SIGNAL_END
    from . import exploratory_events as ev
    from . import dart_multi
    from .exploratory_earnings import earnings_lookup
    look=earnings_lookup(dart_multi.build(dart_multi.load())[0])
    ev.START,ev.END,ev.LAST=date(2024,6,1),date.today(),date.today()
    b=ev.load(adjusted=False);latest=latest_scan(b[0],b[1],b[2],look);del b
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();res={"2022-08..2026-11":window(b[0],b[1],b[2],"2022-08-01","2026-11-30",look)};del b
    a=window_loader()();res["2020-04..2022-07"]=window(a[0],a[1],a[2],"2020-04-01",SIGNAL_END,look);del a
    ok=lambda s:bool(s.get("n",0)>=30 and s["mean_net"]>0 and s["mean_excess"]>0 and s["p_block"]<.05)
    passes=all(ok(w["judged"]) for w in res.values())
    Path(OUT).write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered",judged=f"bottom & {MODE} & volume & earnings",passes=passes,windows=res,latest=latest,
        warning="Earnings from dart_multi (unverified). Latest signals use raw prices and are unproven. Not a recommendation."),
        ensure_ascii=False,default=str,indent=1)+"\n")
    print(passes,json.dumps({w:{k:{x:v[k].get(x) for x in ("n","mean_net","mean_excess","p_block")} for k in ("all","technical","judged","technical_not_improving")} for w,v in res.items()},default=str))
    print(json.dumps(latest,ensure_ascii=False)[:2000])
if __name__=="__main__":main()
