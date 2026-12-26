"""DESCRIPTIVE (VALIDATION_PROTOCOL 2026-12-26), no pass/fail. Owner on newly listed stocks: "신규주인데 이걸로돈은많이잃었엇어",
then "하지만 큰돈을벌수있어 100%이상갈때도있지 물론그반대도되고". How often is each true, and what is left on average?
New listing = a common share (no SPAC, no REIT) first traded 20+ sessions after the loaded window starts, whose number was not
seen before in either market (removes market transfers). Spin-off relistings cannot be told apart and stay in.
Entries: close of day 1 (d1_close), open of day 2 (d2_open), open of day 6 (d6_open, about a week later), open of day 21, day 61.
Owner's follow-up "어떤건 가고 안가고는 어껗게 알까?" (before any result): the day-6 and day-21 entries are also split by whether the
previous close is at or above the day-1 close (_strong / _weak); and new_high = the open after the first session from day 21 to day
120 that closes above every earlier high since listing on turnover >= 1.5x its prior 20-session mean (O'Neil's IPO-base idea).
Outcomes, 0.5% cost: house exits (+20% / weekly -10% / 30 sessions); plain hold for 20 and 60 sessions; within 60 sessions after
entry, share whose high reached 2x entry and share whose low fell to half. A stock with fewer later sessions than needed is left out
and counted. Prices adjusted as in the other studies. Listings 2019-02..2022-07 and 2022-08..2026-08 separately."""
import json
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import mean,median
from .exploratory_breakout import simulate
from .exploratory_fair import common_share

ENTRIES={"d1_close":(0,"close"),"d2_open":(1,"open"),"d6_open":(5,"open"),"d21_open":(20,"open"),"d61_open":(60,"open")}
STOP=("weekly",.10);COST=.005

def new_listings(by,calendar,names,first,last,skip=20):
    start=calendar[skip];seen={}
    for c,s in by.items():
        n=c.split(":")[1];d=s[0]["date"]
        if n not in seen or d<seen[n]:seen[n]=d
    out=[]
    for c,s in by.items():
        d=s[0]["date"];nm=names.get(c) or ""
        if d<start or not(first<=str(d)<=last) or seen[c.split(":")[1]]<d or not common_share(c,nm) or "리츠" in nm:continue
        out.append(c)
    return sorted(out)

def new_high_entry(s):
    hi=max((x["high"] for x in s[:20]),default=0)
    for t in range(20,min(120,len(s)-1)):
        if s[t]["close"]>hi and s[t]["turnover"]>=1.5*mean(x["turnover"] for x in s[t-20:t]):return t+1
        hi=max(hi,s[t]["high"])
    return None

def picks(s):
    out={n:(k,s[k][f]) for n,(k,f) in ENTRIES.items() if len(s)>k}
    for n in ("d6_open","d21_open"):
        if n in out:
            k,p=out[n];out[n+("_strong" if s[k-1]["close"]>=s[0]["close"] else "_weak")]=(k,p)
    k=new_high_entry(s)
    if k:out["new_high"]=(k,s[k]["open"])
    return out

NAMES=[*ENTRIES,"d6_open_strong","d6_open_weak","d21_open_strong","d21_open_weak","new_high"]

def outcome(s,k,price,pos,calendar):
    q=s[k+1:k+61]
    if len(q)<60:return None
    h=simulate(s,k,price,STOP,pos,calendar)
    return dict(house=h["net"] if h["status"]=="measured" else None,h20=q[19]["close"]/price*(1-COST)-1,h60=q[59]["close"]/price*(1-COST)-1,
        doubled=max(x["high"] for x in q)>=2*price,halved=min(x["low"] for x in q)<=.5*price)

def stats(v):
    if not v:return dict(n=0)
    v=sorted(v);k=max(1,round(len(v)*.05))
    return dict(n=len(v),mean=mean(v),median=median(v),win=sum(x>0 for x in v)/len(v),mean_without_best_5pct=mean(v[:-k]) if len(v)>k else None,
        over_100=sum(x>=1 for x in v)/len(v),under_minus_30=sum(x<=-.3 for x in v)/len(v),best=v[-1],worst=v[0])

def window(rows,calendar,names,first,last):
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    for s in by.values():s.sort(key=lambda x:x["date"])
    pos={d:i for i,d in enumerate(calendar)};codes=new_listings(by,calendar,names,first,last);out=dict(listings=len(codes),entries={})
    P={c:picks(by[c]) for c in codes}
    for name in NAMES:
        rs=[o for c in codes if name in P[c] for o in [outcome(by[c],*P[c][name],pos,calendar)] if o]
        out["entries"][name]=dict(n=len(rs),house=stats([r["house"] for r in rs if r["house"] is not None]),hold20=stats([r["h20"] for r in rs]),
            hold60=stats([r["h60"] for r in rs]),reached_double=mean(r["doubled"] for r in rs) if rs else None,fell_to_half=mean(r["halved"] for r in rs) if rs else None)
    out["sample_names"]=[names.get(c) for c in codes[:15]]
    return out

def main():
    from . import exploratory_events as ev
    from .unseen_test import window_loader
    a=window_loader()();res={"2019-22":window(a[0],a[1],a[2],"2019-02-01","2022-07-31")};del a
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();res["2022-26"]=window(b[0],b[1],b[2],"2022-08-01","2026-08-31");del b
    Path("research/status/exploratory_new_listing.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="descriptive",
        requested_by="owner",results=res,warning="Descriptive. Spin-off relistings included. Not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    print(json.dumps(res,ensure_ascii=False))
if __name__=="__main__":main()
