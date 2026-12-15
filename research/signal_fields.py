"""Extra signal-time attributes for the forward log (definitions frozen 2026-12-15, see VALIDATION_PROTOCOL)."""
from bisect import bisect_right
from collections import defaultdict

def rs_table(by,calendar,day):
    """{code: percentile 0-100} within each market at the last session on or before day."""
    i=bisect_right(calendar,day)-1
    if i<0:return {}
    d=calendar[i];scores=defaultdict(list)
    for code,s in by.items():
        idx={x["date"]:k for k,x in enumerate(s[-300:])};sub=s[-300:]
        k=idx.get(d)
        if k is None or k<252:continue
        c=sub[k]["close"]
        scores[code.split(":")[0]].append((2*(c/sub[k-126]["close"]-1)+(c/sub[k-252]["close"]-1),code))
    out={}
    for m,v in scores.items():
        v.sort();n=len(v)
        for r,(_,code) in enumerate(v):out[code]=round(100*r/(n-1),1) if n>1 else 50.0
    return out

def weekly_fields(b,i):
    if i is None or i<23:return {}
    rest=b[i-8:i]
    lo=min(x["low"] for x in rest);hi=max(x["high"] for x in rest)
    closes=[x["close"] for x in b[i-2:i+1]]
    avg=lambda xs:sum(xs)/len(xs) if xs else 0
    base=avg([x["turnover"] for x in b[i-23:i-3]]);prev10=avg([x["turnover"] for x in b[i-10:i]])
    return dict(extension=b[i]["close"]/lo-1,rest_depth=(hi-lo)/hi,tight3=max(closes)/min(closes)-1,
        dryup=avg([x["turnover"] for x in b[i-3:i]])/base if base else None,
        rebreak_volume=b[i]["turnover"]/prev10 if prev10 else None)

def liquidity20(s,day):
    xs=[x for x in s if x["date"]<=day][-20:]
    return sum(x["turnover"] for x in xs)/len(xs) if len(xs)==20 else None

def earnings_accel(records,code,asof):
    """records: dart_multi records. asof 'YYYYMMDD'. True/False/None."""
    for scope in ("CFS","OFS"):
        q={(r["year"],r["quarter"]):r["operating_profit"] for r in records
           if r["code"]==code and r["scope"]==scope and r["available_on"]<=asof and r.get("operating_profit") is not None}
        if not q:continue
        y,qq=max(q)
        def prev(y,qq):return (y,qq-1) if qq>1 else (y-1,4)
        def yoy(k):
            a=q.get(k);b=q.get((k[0]-1,k[1]))
            return None if a is None or b is None or b==0 else (a-b)/abs(b)
        g1,g0=yoy((y,qq)),yoy(prev(y,qq))
        return None if g1 is None or g0 is None else g1>g0
    return None

def pop_settle(b,i):
    """Owner's 'rose once, then settled back' measured at week i (definitions frozen 2026-12-15):
    base = lowest weekly low of weeks i-25..i; peak = highest high from the base week to week i-1;
    settle_low = lowest low from the peak week to week i-1."""
    if i is None or i<25:return {}
    lo=min(range(i-25,i+1),key=lambda k:b[k]["low"]);base=b[lo]["low"]
    if lo>=i or not base:return {}
    p=max(range(lo,i),key=lambda k:b[k]["high"]);peak=b[p]["high"]
    settle=min(b[k]["low"] for k in range(p,i))
    return dict(pop=peak/base-1,pullback=1-settle/peak,above_settle=b[i]["close"]/settle-1,from_base=b[i]["close"]/base-1)

LOWVOL_CUT=0.030719569004857512;SLOPE_CUT=-0.016447014053948217   # frozen 2026-12-15 from exploratory_discovery
def calm_trend(s,day,b,i):
    """Discovery rule 1: 60-session daily volatility <= 3.07% and 20w line not falling more than 1.6% over 4 weeks."""
    from statistics import pstdev
    xs=[x for x in s if x["date"]<=day][-61:]
    if len(xs)<61 or i is None or i<23:return {}
    c=[x["close"] for x in xs];vol=pstdev([c[k]/c[k-1]-1 for k in range(1,61)])
    w=[x["close"] for x in b];m=lambda k:sum(w[k-19:k+1])/20
    slope=m(i)/m(i-4)-1
    return dict(volatility60=vol,slope_20w=slope,calm_trend=bool(vol<=LOWVOL_CUT and slope>=SLOPE_CUT))
