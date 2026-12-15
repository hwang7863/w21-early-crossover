"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-15): the owner's 'rose once, then settled back' idea.
Test 1: uptrend_rebreak signals split into thirds by the size of the rise before them (pop, signal_fields.pop_settle).
Test 2: first_rise_settle, a pattern needing only 26 weeks of history:
  week i: 5w line crosses above the 10w line (same trigger as the owner's pattern);
  base = lowest low of weeks i-25..i-3; peak = highest high after the base up to i-1, 30% <= peak/base-1 <= 100%;
  at least 2 weeks since the peak; the settle low after the peak is >= 10% below the peak and keeps at least half of the
  rise (settle >= base + (peak-base)/2); 8-week cooldown.
Both use the fair re-test universe (common shares, 20-session turnover >= 3bn) and its matched controls and week-block p."""
import json
from collections import defaultdict
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean
from .signal_fields import pop_settle
from .exploratory_fair import run_window,common_share,features,LIQ

def ma(c,k,n):return sum(c[k-n+1:k+1])/n

def first_rise(bars,cooldown=8):
    out=[];last=-99;c=[b["close"] for b in bars]
    for i in range(26,len(bars)):
        if any((bars[k]["week"]-bars[k-1]["week"]).days!=7 for k in range(i-25,i+1)):continue
        if not(ma(c,i,5)>ma(c,i-1,5) and ma(c,i-1,5)<=ma(c,i-1,10) and ma(c,i,5)>ma(c,i,10)):continue
        lo=min(range(i-25,i-2),key=lambda k:bars[k]["low"]);base=bars[lo]["low"]
        if not base:continue
        p=max(range(lo+1,i),key=lambda k:bars[k]["high"]);peak=bars[p]["high"]
        pop=peak/base-1
        if not(.30<=pop<=1.00) or i-p<2:continue
        settle=min(bars[k]["low"] for k in range(p,i))
        if 1-settle/peak<.10 or settle<base+(peak-base)/2:continue
        if i-last>cooldown:
            out.append((i,"first_rise_settle",dict(pop=pop,pullback=1-settle/peak)));last=i
    return out

def tercile_cuts(v):
    v=sorted(v);n=len(v)
    return (v[n//3],v[2*n//3]) if n>=3 else (None,None)

def analyse(ev,cal,pos,by,names,keep):
    from .weekly import weekly
    bars=weekly([x for s in by.values() for x in s],cal,max(cal))
    bidx={c:{str(b["week"]):i for i,b in enumerate(bs)} for c,bs in bars.items()}
    dix={c:{x["date"]:k for k,x in enumerate(s)} for c,s in by.items()}
    def liquid(e):
        k=dix[e["code"]].get(date.fromisoformat(e["entry_date"]))
        f=features(by[e["code"]],k) if k is not None else None
        return common_share(e["code"],e.get("name")) and f and f["turn"]>=LIQ
    up=[e for e in ev if e["pattern"]=="uptrend_rebreak" and keep(e)]
    for e in up:
        e["pop"]=pop_settle(bars[e["code"]],bidx[e["code"]].get(e["week"])).get("pop")
    pops=[e["pop"] for e in up if e["pop"] is not None and liquid(e)]
    a,b=tercile_cuts(pops)
    groups={"low":lambda e:e.get("pop") is not None and e["pop"]<a,"mid":lambda e:e.get("pop") is not None and a<=e["pop"]<b,
            "high":lambda e:e.get("pop") is not None and e["pop"]>=b}
    t1={g:run_window(ev,cal,by,pos,names,lambda e,f=f:keep(e) and f(e)) for g,f in groups.items()}
    t2=run_window(ev,cal,by,pos,names,keep,pattern="first_rise_settle")
    gcg=[dict(week=e["week"],entry=e["entry_date"],net_w10=e["outcomes"]["t20_w10"].get("net")) for e in ev
         if e["pattern"]=="first_rise_settle" and e["code"]=="KOSDAQ:340450"]
    return dict(pop_tercile_cuts=[a,b],test1=t1,test2=t2,first_rise_340450=gcg)

def main():
    from . import exploratory_pullback as pb
    from .unseen_test import window_loader,PRICE_END,SIGNAL_END
    orig=pb.patterns
    pb.patterns=lambda bars,cooldown=pb.COOLDOWN:orig(bars,cooldown)+first_rise(bars)
    captured={}
    def capture(f):
        def g(*a,**k):
            r=f(*a,**k);captured["names"]=r[2];return r
        return g
    res={}
    pb.load=capture(pb.load)
    ev,cal,pos,by=pb.build_events()
    res["2022-08..2026-11"]=analyse(ev,cal,pos,by,captured["names"],lambda e:e["week"]>SIGNAL_END);del ev,by
    pb.load=capture(window_loader());pb.END=PRICE_END
    ev,cal,pos,by=pb.build_events()
    res["2020-04..2022-07"]=analyse(ev,cal,pos,by,captured["names"],lambda e:e["week"]<=SIGNAL_END);del ev,by
    verdict={}
    for pol in ("t20_w10","t20_w7"):
        verdict[f"test1|{pol}"]=all(r["test1"]["low"][pol]["mean"] is not None and r["test1"]["low"][pol]["mean"]>0
            and r["test1"]["low"][pol]["matched"]["beats"] and r["test1"]["low"][pol]["mean"]>(r["test1"]["high"][pol]["mean"] or 0) for r in res.values())
        verdict[f"test2|{pol}"]=all(r["test2"][pol]["mean"] is not None and r["test2"][pol]["mean"]>0 and r["test2"][pol]["matched"]["beats"] for r in res.values())
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_in_sample",windows=res,verdict=verdict,
        warning="In-sample (data seen before). Pop limits 30-100% taken from one owner example. Not a recommendation.")
    Path("research/status/exploratory_first_rise_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(verdict))
if __name__=="__main__":main()
