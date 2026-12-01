"""Research-only sector features. Inputs must be point-in-time weekly observations.
Each record: week (Friday date), code (stable identifier), sector (known that week),
ret (adjusted weekly total return), turnover (nonnegative weekly currency value).
Caller must verify universe completeness, classification availability and calendar.
"""
from collections import defaultdict
from datetime import timedelta
from math import isfinite, prod, ceil
from statistics import mean

def sector_history(records, asof, min_members=5, top_fraction=.20):
    if min_members<2 or not 0<top_fraction<=1: raise ValueError("invalid parameters")
    dates=defaultdict(dict)
    for x in records:
        w=x['week']
        if w>asof: continue
        if w.weekday()!=4 or x['code'] in dates[w]: raise ValueError("invalid or duplicate week")
        if not x['sector']: raise ValueError("missing sector")
        if not isfinite(x['ret']) or x['ret']<-1 or not isfinite(x['turnover']) or x['turnover']<0: raise ValueError("invalid observations")
        dates[w][x['code']]=x
    history=defaultdict(dict)
    output=[]
    for w, members in sorted(dates.items()):
        groups=defaultdict(list)
        for x in members.values(): groups[x['sector']].append(x)
        market=mean(x['ret'] for x in members.values())
        eligible={}
        for s,a in groups.items():
            if len(a)<min_members: continue
            history[s][w]=dict(ret=mean(x['ret'] for x in a),market=market,breadth=mean(x['ret']>0 for x in a),turnover=sum(x['turnover'] for x in a),members=len(a))
            h=history[s]
            prev=[h.get(w-timedelta(weeks=i)) for i in range(13)]
            if any(x is None for x in prev): continue
            def relative(n):
                return prod(1+x['ret'] for x in prev[:n])-prod(1+x['market'] for x in prev[:n])
            denom=mean(x['turnover'] for x in prev[3:13])
            eligible[s]=dict(sector=s,week=w,rs2=relative(2),rs3=relative(3),rs4=relative(4),breadth=prev[0]['breadth'],turnover_ratio=mean(x['turnover'] for x in prev[:3])/denom if denom>0 else None,members=len(a),research_only=True)
        if not eligible: continue
        ranked=sorted(eligible.values(),key=lambda x:(-x['rs3'],x['sector']))
        cutoff=ranked[ceil(len(ranked)*top_fraction)-1]['rs3']
        for x in ranked:
            x['leading']=x['rs3']>=cutoff and x['rs3']>0
            output.append(x)
    by=defaultdict(dict)
    for x in output:
        s,w=x['sector'],x['week']
        h=by[s]
        prev=h.get(w-timedelta(weeks=1))
        if not x['leading']:
            x['age']=0
            x['phase']='cooling' if prev and prev['leading'] else 'not_leading'
        elif prev and prev['leading']:
            x['age']=prev['age']+1
            x['phase']='continuing'
        else:
            x['age']=1
            prior=[h.get(w-timedelta(weeks=i)) for i in range(1,5)]
            x['phase']='reentry' if prev and any(y and y['leading'] for y in prior[1:]) else 'new_or_unknown'
        h[w]=x
    return output
