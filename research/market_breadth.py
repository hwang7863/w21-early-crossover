"""Owner question (2026-12-18): 2026 was a huge year for KOSPI, so why did the rules look weak?
Per market and calendar year: a market-cap-weighted index proxy (close x listed shares, like the official index),
the same without the two largest stocks, an equal-weight index (the typical stock), the median stock's year
return and the share of stocks that rose. Daily returns clipped to +-30% to blunt split errors. Raw KRX prices."""
import json
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import median
from . import exploratory_events as ev

def main():
    ev.START,ev.END,ev.LAST=date(2021,6,1),date.today(),date.today()
    rows,calendar,names,_,_=ev.load(keep=("listed_shares",),adjusted=False)
    pos={d:i for i,d in enumerate(calendar)}
    by=defaultdict(dict)
    for x in rows:
        if x.get("quality")=="ok_raw" and x["code"].split(":")[1].endswith("0"):by[x["code"]][x["date"]]=x
    daily=defaultdict(lambda:defaultdict(lambda:[0.0,0.0,0.0,0.0,0.0,0]))   # market -> day -> [cap*r, cap, cap*r ex2, cap ex2, sum r, n]
    lastcap={}
    for code,s in by.items():
        m=code.split(":")[0]
        for d,x in s.items():
            i=pos[d]
            if i==0:continue
            p=s.get(calendar[i-1])
            if not p or not p["close"]:continue
            r=max(-.3,min(.3,x["close"]/p["close"]-1));cap=p["close"]*(p.get("listed_shares") or 0)
            c=daily[m][d];c[0]+=cap*r;c[1]+=cap;c[4]+=r;c[5]+=1
            lastcap[code]=cap
    # two largest by latest cap per market
    top={}
    for m in ("KOSPI","KOSDAQ"):
        top[m]=sorted([c for c in lastcap if c.startswith(m)],key=lambda c:-lastcap[c])[:2]
    for code in sum(top.values(),[]):
        s=by[code];m=code.split(":")[0]
        for d,x in s.items():
            i=pos[d]
            p=s.get(calendar[i-1]) if i else None
            if not p or not p["close"]:continue
            r=max(-.3,min(.3,x["close"]/p["close"]-1));cap=p["close"]*(p.get("listed_shares") or 0)
            daily[m][d][2]+=cap*r;daily[m][d][3]+=cap
    out={}
    for m,days in daily.items():
        yrs=defaultdict(lambda:[1.0,1.0,1.0])
        for d in sorted(days):
            c=days[d];y=yrs[d.year]
            if c[1]>0:y[0]*=1+c[0]/c[1]
            if c[1]-c[3]>0:y[1]*=1+(c[0]-c[2])/(c[1]-c[3])
            if c[5]:y[2]*=1+c[4]/c[5]
        res={}
        for yr,(cw,ex2,ew) in sorted(yrs.items()):
            stock=[]
            for code,s in by.items():
                if not code.startswith(m):continue
                ds=sorted(d for d in s if d.year==yr)
                if len(ds)<60:continue
                stock.append(s[ds[-1]]["close"]/s[ds[0]]["close"]-1)
            res[str(yr)]=dict(cap_weighted=cw-1,cap_weighted_ex_top2=ex2-1,equal_weight=ew-1,
                median_stock=median(stock) if stock else None,share_up=sum(v>0 for v in stock)/len(stock) if stock else None,stocks=len(stock),
                first=str(min(d for d in days if d.year==yr)),last=str(max(d for d in days if d.year==yr)))
        out[m]=dict(top2=[names.get(c) for c in top[m]],years=res)
    Path("research/status/market_breadth.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        data_through=str(calendar[-1]),source="KRX daily snapshots in D1 (raw prices, listed shares)",markets=out),ensure_ascii=False,indent=1)+"\n")
    print(json.dumps(out,ensure_ascii=False)[:3000])
if __name__=="__main__":main()
