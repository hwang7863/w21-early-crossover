"""PRE-REGISTERED fair re-test of the base pattern (VALIDATION_PROTOCOL 2026-12-15).
Signals and controls: common shares only, 20-session average turnover >= 3bn KRW. Controls per signal, same market and
entry day, 20 draws: 'matched' (same volatility and turnover deciles) and 'trend_only' (trend part of the pattern without
the re-break). Week-block bootstrap of (actual - mean control) differences."""
import json,random
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime,timezone,date,timedelta
from pathlib import Path
from statistics import mean,pstdev
from .exploratory_breakout import simulate

LIQ=3e9;DRAWS=20;BOOT=2000

def common_share(code,name):
    return code.split(":")[1].endswith("0") and "스팩" not in (name or "")

def features(s,k):
    """60-session daily-return volatility and 20-session average turnover before series index k (None if short)."""
    if k<61:return None
    c=[x["close"] for x in s[k-61:k]]
    r=[c[i]/c[i-1]-1 for i in range(1,len(c))]
    return dict(vol=pstdev(r),turn=mean(x["turnover"] for x in s[k-20:k]))

def deciles(values):
    v=sorted(values);n=len(v)
    cuts=[v[int(n*q/10)] for q in range(1,10)] if n>=10 else []
    return lambda x:bisect_right(cuts,x)

def trend_ok(bars,i):
    if i<68:return False
    c=[b["close"] for b in bars]
    ma=lambda k,n:sum(c[k-n+1:k+1])/n
    return ma(i,60)>ma(i-8,60) and ma(i,20)>ma(i,60) and c[i]>ma(i,60)

def block_p(diffs_by_week,boot=BOOT,seed=5):
    weeks=list(diffs_by_week);rng=random.Random(seed)
    tot=lambda ws:sum(sum(diffs_by_week[w]) for w in ws)/max(1,sum(len(diffs_by_week[w]) for w in ws))
    actual=tot(weeks);le=0
    for _ in range(boot):
        le+=tot([rng.choice(weeks) for _ in weeks])<=0
    return actual,(le+1)/(boot+1)

def run_window(events,calendar,by,pos,names,keep,seed=3,pattern="uptrend_rebreak"):
    from .weekly import weekly
    from .exploratory_pullback import STOPS
    rng=random.Random(seed)
    dix={c:{x["date"]:k for k,x in enumerate(s)} for c,s in by.items()}
    sig=[e for e in events if e["pattern"]==pattern and keep(e)]
    asof=max(calendar)
    bars=weekly([x for s in by.values() for x in s],calendar,asof)
    bidx={c:{b["week"]:i for i,b in enumerate(bs)} for c,bs in bars.items()}
    signal_weeks=defaultdict(set)
    for e in sig:signal_weeks[e["week"]].add(e["code"])
    days=sorted({date.fromisoformat(e["entry_date"]) for e in sig})
    pool={}
    for d in days:
        for m in ("KOSPI","KOSDAQ"):
            el=[]
            for c,s in by.items():
                if not c.startswith(m+":") or not common_share(c,names.get(c)):continue
                k=dix[c].get(d)
                if k is None:continue
                f=features(s,k)
                if f and f["turn"]>=LIQ:el.append((c,k,f))
            if not el:continue
            dv=deciles([f["vol"] for _,_,f in el]);dt=deciles([f["turn"] for _,_,f in el])
            pool[(m,d)]=[(c,k,dv(f["vol"]),dt(f["turn"])) for c,k,f in el]
    cache={}
    def outcome(c,k,pol):
        key=(c,k,pol)
        if key not in cache:
            s=by[c];cache[key]=simulate(s,k,s[k]["open"],STOPS[pol],pos,calendar)
        return cache[key]
    out={}
    removed=0
    for pol in ("t20_w10","t20_w7"):
        rows=[];removed=0
        for e in sig:
            o=e["outcomes"][pol]
            if o["status"]!="measured":continue
            d=date.fromisoformat(e["entry_date"]);m=e["market"];c=e["code"];s=by[c];k=dix[c][d]
            f=features(s,k)
            if not common_share(c,e.get("name")) or not f or f["turn"]<LIQ or (m,d) not in pool:removed+=1;continue
            P=pool[(m,d)];me=next((x for x in P if x[0]==c),None)
            if me is None:removed+=1;continue
            wk=date.fromisoformat(e["week"])
            cells={"matched":[x for x in P if x[0]!=c and x[2]==me[2] and x[3]==me[3]] or [x for x in P if x[0]!=c and x[2]==me[2]],
                   "trend_only":[x for x in P if x[0] not in signal_weeks[e["week"]] and x[0] in bidx and wk in bidx[x[0]] and trend_ok(bars[x[0]],bidx[x[0]][wk])]}
            ctrl={}
            for name,cand in cells.items():
                nets=[]
                for x in rng.sample(cand,min(len(cand),DRAWS*2)):
                    r=outcome(x[0],x[1],pol)
                    if r["status"]=="measured":nets.append(r["net"])
                    if len(nets)>=DRAWS:break
                ctrl[name]=mean(nets) if nets else None
            rows.append(dict(week=e["week"],year=e["entry_date"][:4],net=o["net"],**ctrl))
        res=dict(signals=len(rows),removed_by_universe=removed,mean=mean(r["net"] for r in rows) if rows else None)
        for name in ("matched","trend_only"):
            rs=[r for r in rows if r[name] is not None]
            byw=defaultdict(list)
            for r in rs:byw[r["week"]].append(r["net"]-r[name])
            diff,p=block_p(byw) if rs else (None,None)
            years={}
            for r in rs:years.setdefault(r["year"],[]).append(r["net"]-r[name])
            res[name]=dict(n=len(rs),weeks=len(byw),control_mean=mean(r[name] for r in rs) if rs else None,
                mean_difference=diff,p_block=p,beats=bool(rs and diff>0 and p<.05),
                by_year={y:dict(n=len(v),mean_difference=mean(v)) for y,v in sorted(years.items())})
        out[pol]=res
    return out

def main():
    from . import exploratory_pullback as pb
    from .unseen_test import window_loader,PRICE_END,SIGNAL_END
    captured={}
    def capture(f):
        def g(*a,**k):
            r=f(*a,**k);captured["names"]=r[2];return r
        return g
    res={}
    pb.load=capture(pb.load)
    ev,cal,pos,by=pb.build_events()
    res["2022-08..2026-11"]=run_window(ev,cal,by,pos,captured["names"],lambda e:e["week"]>SIGNAL_END);del ev,by
    pb.load=capture(window_loader());pb.END=PRICE_END
    ev,cal,pos,by=pb.build_events()
    res["2020-04..2022-07"]=run_window(ev,cal,by,pos,captured["names"],lambda e:e["week"]<=SIGNAL_END);del ev,by
    verdict={f"{pol}|{c}":all(res[w][pol][c]["beats"] for w in res) for pol in ("t20_w10","t20_w7") for c in ("matched","trend_only")}
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_in_sample",liquidity_floor_krw=LIQ,
        draws=DRAWS,bootstrap=BOOT,windows=res,verdict=verdict,
        warning="In-sample; current names used to drop SPACs. Week-block bootstrap. Not a recommendation.")
    Path("research/status/exploratory_fair_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(verdict),json.dumps({w:{p:{c:(v[c]["mean_difference"],v[c]["p_block"]) for c in ("matched","trend_only")} for p,v in r.items()} for w,r in res.items()},default=str))
if __name__=="__main__":main()
