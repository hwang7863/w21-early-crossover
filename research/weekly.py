"""W21 research engine: pure Python, offline, no orders.
Input: adjusted daily OHLC, point-in-time identifiers and verified trading calendar.
Raw KRX data may be explored but must not be treated as validated research.
"""
from datetime import date, timedelta
from collections import defaultdict
from statistics import mean
from math import isfinite

def week_end(d):
    return d + timedelta(days=4-d.weekday())

def weekly(rows, calendar, asof):
    """Rows: date (date), code, open/high/low/close, turnover.
    Calendar: complete exchange sessions, including holidays excluded.
    Incomplete or missing stock weeks are not silently filled.
    """
    sessions=defaultdict(set)
    for d in calendar:
        if d<=asof and week_end(d)<=asof:
            sessions[week_end(d)].add(d)
    groups=defaultdict(dict)
    for x in rows:
        d=x['date']
        if d>asof or d not in sessions.get(week_end(d),set()): continue
        k=(x['code'],week_end(d))
        if d in groups[k]: raise ValueError('duplicate daily row')
        vals=[float(x[a]) for a in ('open','high','low','close','turnover')]
        o,h,l,c,t=vals
        if not all(isfinite(v) for v in vals) or min(o,h,l,c)<=0 or t<0 or h<max(o,c) or l>min(o,c):
            raise ValueError('invalid OHLC')
        groups[k][d]=vals
    out=defaultdict(list)
    for (code,w),days in sorted(groups.items()):
        if set(days)!=sessions[w]: continue
        a=[days[d] for d in sorted(days)]
        out[code].append(dict(week=w,open=a[0][0],high=max(v[1] for v in a),low=min(v[2] for v in a),close=a[-1][3],turnover=sum(v[4] for v in a)))
    return dict(out)

def signal(bars, medium=20, gap_limit=.03):
    """Last completed week only. No look-ahead. Research hypothesis."""
    if medium not in (20,21): raise ValueError('medium must be 20 or 21')
    if len(bars)<26: return None
    b=bars[-26:]
    if any((y['week']-x['week']).days!=7 for x,y in zip(b,b[1:])): return None
    c=[x['close'] for x in b]
    def ma(n,lag=0): return mean(c[len(c)-lag-n:len(c)-lag])
    s,m=ma(5),ma(medium)
    g=s/m-1
    prior=ma(5,1)/ma(medium,1)-1
    rising=s>ma(5,1)>ma(5,2)
    pre=rising and -gap_limit<=g<0 and g>prior
    cross=rising and prior<0<=g
    # Chronological peak-to-trough, not an unordered high/low ratio.
    peak=b[0]['high']; dd=0
    for x in b[1:]:
        dd=max(dd,1-x['low']/peak)
        peak=max(peak,x['high'])
    rebound=c[-1]/min(x['low'] for x in b)-1
    return dict(week=b[-1]['week'],sma5=s,sma_medium=m,gap=g,prior_gap=prior,
        phase='pre_cross' if pre else 'cross' if cross else 'none',
        rising=rising,drawdown=dd,rebound=rebound,
        base_reversal=dd>=.30 and rebound>=.10,
        turnover_ratio=b[-1]['turnover']/mean(x['turnover'] for x in b[-11:-1]) if mean(x['turnover'] for x in b[-11:-1])>0 else None,
        medium_slope=m/ma(medium,1)-1,
        research_only=True)

def scan(rows, calendar, asof, medium=20):
    result=[]
    for code,bars in weekly(rows,calendar,asof).items():
        if not bars or bars[-1]['week']!=week_end(asof if asof.weekday()>=4 else asof-timedelta(days=7)): continue
        s=signal(bars,medium)
        if s and s['phase']!='none': result.append(dict(code=code,medium=medium,**s))
    return result

# KRX closing days announced in advance; add new ones here. Needed because a week whose last days are closed is complete before Friday.
CLOSED={"2026-12-25","2026-12-31","2027-01-01"}
def last_completed(asof):
    """Last week whose every session is already in the data (asof = latest session). Uses only the calendar, never later prices."""
    from datetime import timedelta
    end=week_end(asof);d=asof+timedelta(days=1)
    while d<=end and str(d) in CLOSED:d+=timedelta(days=1)
    return end if d>end or asof.weekday()>=4 else end-timedelta(days=7)
