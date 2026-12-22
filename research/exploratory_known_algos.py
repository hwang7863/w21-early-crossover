"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-22): owner "지금 이안에서 분명 공통된규칙이있을거야 다른 깃허브나 다른 자료를
찾아서 매칭시켜봐 알고리즘을 찾아야해". Well-known public breakout algorithms (as described in public screeners on GitHub,
e.g. Minervini Trend Template / VCP, Qullamaggie breakout, Weinstein stage 2), translated to completed WEEKLY bars, plus the
profile of the 26 forward-log stocks that reached +20% in Dec 2026 (derived from that week only, so all history is new to it).
Sample, entry and exit as the discovery test (liquid common shares, every week, next open; +20% / weekly -10% / 30 sessions)
with the owner's price rule (>= 3,000 won, >= 100bn won). RS = percentile of the 26-week return within the week's sample.
Rules (frozen before the run; weekly approximations: 10w ~ 50d, 30w ~ 150d, 40w ~ 200d):
  TT      close > 30w & 40w avg; 30w > 40w; 40w avg up vs 4 weeks ago; 10w > 30w; close > 10w;
          close >= 1.30 x 52w low; close >= 0.75 x 52w high; RS >= 70
  TT_BO   TT and close above the highest high of the previous 6 weeks and week turnover >= 1.5 x prior 10-week average
  QM      pop >= 30% (base to peak, 26w) and 60-day volatility >= 4% and 8-week rest depth <= 25% and close above the
          previous 6-week high and turnover >= 1.5x and RS >= 80
  ST2     close crosses above the 30w avg this week, 30w avg not lower than 4 weeks ago, turnover >= 2x
  WIN26   pop >= 75% and turnover >= 2x and 60-day volatility >= 5%   (Dec-2026 winners' medians)
Pass (each rule): mean net > 0 and mean excess > 0 in BOTH 2020-04..2022-07 and 2022-08..2026-11, and 2022-26 week-block
p < 0.05/5. Exploratory: 2022-26 was seen in earlier studies of other rules."""
import json
from collections import defaultdict
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc

RULES=("TT","TT_BO","QM","ST2","WIN26")
_wf=dsc.week_features
def ma(c,k,n):return sum(c[k-n+1:k+1])/n

def week_features(b,i):
    f=_wf(b,i)
    if not f:return f
    c=[x["close"] for x in b]
    f.update(ma10=ma(c,i,10),ma30=ma(c,i,30),ma40=ma(c,i,40),ma40_4=ma(c,i-4,40),ma30_4=ma(c,i-4,30),ma30_prev=ma(c,i-1,30),
        prev_close=c[i-1],hi52=max(x["high"] for x in b[i-51:i+1]),lo52=min(x["low"] for x in b[i-51:i+1]),
        high6=max(x["high"] for x in b[i-6:i]),close=c[i])
    return f

def add_rs(rows):
    byw=defaultdict(list)
    for r in rows:byw[r["week"]].append(r)
    for v in byw.values():
        v.sort(key=lambda r:r["r26"]);n=len(v)
        for k,r in enumerate(v):r["rs"]=100*k/(n-1) if n>1 else 50

def tt(r):
    c=r["close"]
    return (c>r["ma30"] and c>r["ma40"] and r["ma30"]>r["ma40"] and r["ma40"]>r["ma40_4"] and r["ma10"]>r["ma30"] and c>r["ma10"]
            and c>=1.3*r["lo52"] and c>=.75*r["hi52"] and r["rs"]>=70)
def breakout(r,vol):return r["close"]>r["high6"] and (r["rebreak_volume"] or 0)>=vol
def match(name,r):
    if name=="TT":return tt(r)
    if name=="TT_BO":return tt(r) and breakout(r,1.5)
    if name=="QM":return r["pop"]>=.30 and r["volatility"]>=.04 and r["rest_depth"]<=.25 and breakout(r,1.5) and r["rs"]>=80
    if name=="ST2":return r["prev_close"]<=r["ma30_prev"] and r["close"]>r["ma30"] and r["ma30"]>=r["ma30_4"] and (r["rebreak_volume"] or 0)>=2
    if name=="WIN26":return r["pop"]>=.75 and (r["rebreak_volume"] or 0)>=2 and r["volatility"]>=.05
    raise ValueError(name)

def stats(rows):
    if not rows:return dict(n=0)
    p,weeks=dsc.block_p(rows)
    yrs=defaultdict(list)
    for r in rows:yrs[r["entry"][:4]].append(r)
    return dict(n=len(rows),weeks=weeks,mean_net=mean(r["net"] for r in rows),mean_excess=mean(r["excess"] for r in rows),
        win_rate=sum(r["net"]>0 for r in rows)/len(rows),hit20_rate=sum(r["net"]>=.19 for r in rows)/len(rows),p_block=p,
        by_year={y:dict(n=len(v),mean_net=mean(r["net"] for r in v)) for y,v in sorted(yrs.items())},
        recent=[dict(name=r.get("name"),week=r["week"],net=round(r["net"],3)) for r in sorted(rows,key=lambda r:r["week"])[-5:]])

def run(rows):
    add_rs(rows)
    base=dict(n=len(rows),mean_net=mean(r["net"] for r in rows),hit20_rate=sum(r["net"]>=.19 for r in rows)/len(rows))
    return dict(base=base,rules={n:stats([r for r in rows if match(n,r)]) for n in RULES})

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=week_features
    res={}
    a=window_loader()();s=flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END);del a
    res["2020-22"]=run(s);del s
    flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();s=flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30");del b
    res["2022-26"]=run(s);del s
    alpha=.05/len(RULES);passes={}
    for n in RULES:
        a,b=res["2020-22"]["rules"][n],res["2022-26"]["rules"][n]
        passes[n]=bool(a.get("n") and b.get("n") and a["mean_net"]>0 and a["mean_excess"]>0 and b["mean_net"]>0 and b["mean_excess"]>0 and b["p_block"]<alpha)
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",requested_by="owner",alpha=alpha,
        results=res,passes=passes,warning="Weekly approximations of public screeners; RS within the liquid sample only. Not a recommendation.")
    Path("research/status/exploratory_known_algos.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(dict(passes=passes,**{k:{n:{m:round(x[m],4) for m in ("mean_net","mean_excess","hit20_rate","p_block")} | {"n":x["n"]} for n,x in v["rules"].items() if x.get("n")} for k,v in res.items()}),ensure_ascii=False))
if __name__=="__main__":main()
