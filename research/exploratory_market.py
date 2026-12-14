"""PRE-REGISTERED market-direction test (VALIDATION_PROTOCOL 2026-12-14). Does checking the market first help the owner's
uptrend_rebreak trades? Index = our equal-weight index per market; volume = the market's total turnover. A signal uses
its market's state at the close before its entry session. See the protocol for rules M1-M5 and the pass conditions."""
import json
from bisect import bisect_left
from collections import defaultdict
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean

DIST_DROP=-.002;DIST_MAX=4;FTD_GAIN=.015;FTD_DAY=4;FTD_EXIT_DIST=5;WINDOW=25
RULES=("M1","M2","M3","M4","M5")

def states(levels,turnover):
    """Per-session dict of rule booleans (None while a mean is not yet defined), from closes up to that session."""
    n=len(levels);out=[];dist=[];state="down";low=None;low_i=None;rally_low=None
    def avg(i,k):return sum(levels[i-k+1:i+1])/k if i>=k-1 else None
    for i in range(n):
        r=levels[i]/levels[i-1]-1 if i else 0.0
        up_vol=i>0 and turnover[i]>turnover[i-1]
        dist.append(i>0 and r<=DIST_DROP and up_vol)
        dcount=sum(dist[max(0,i-WINDOW+1):i+1])
        m50,m200=avg(i,50),avg(i,200);m50p=avg(i-10,50) if i>=10 else None
        if state=="down":
            if low is None or levels[i]<low:low,low_i=levels[i],i
            elif i-low_i>=FTD_DAY-1 and r>=FTD_GAIN and up_vol:
                state="up";rally_low=low;dist_start=i
        else:
            recent=sum(dist[max(dist_start+1,i-WINDOW+1):i+1])
            if recent>=FTD_EXIT_DIST or levels[i]<rally_low:
                state="down";low,low_i=levels[i],i
        out.append(dict(
            M1=None if m50 is None else levels[i]>m50,
            M2=None if m200 is None else levels[i]>m200,
            M3=None if m50 is None or m50p is None else (levels[i]>m50 and m50>m50p),
            M4=None if i<WINDOW else dcount<=DIST_MAX,
            M5=state=="up"))
    return out

def market_series(by,calendar):
    from .exploratory_user_exits import index_trend
    rows=[x for s in by.values() for x in s]
    trend=index_trend(rows,calendar)
    tv=defaultdict(lambda:defaultdict(float))
    for x in rows:tv[x["code"].split(":")[0]][x["date"]]+=x["turnover"]
    out={}
    for m,(days,levels) in trend.items():
        st=states(levels,[tv[m].get(d,0.0) for d in days])
        out[m]=(days,st,levels)
    return out

def state_before(ms,market,entry_date):
    days,st,_=ms[market];i=bisect_left(days,entry_date)-1
    return st[i] if i>=0 else None

def summarize(nets):
    return dict(n=len(nets),mean=mean(nets),profit_share=mean(x>0 for x in nets)) if nets else dict(n=0)

def evaluate(trades,years=range(2020,2027)):
    """trades: dicts with net, year, window, allow{rule:bool|None}. Returns per-rule comparison and verdict parts."""
    out={}
    for r in RULES:
        known=[t for t in trades if t["allow"][r] is not None]
        inn=[t["net"] for t in known if t["allow"][r]];outn=[t["net"] for t in known if not t["allow"][r]]
        res=dict(taken=summarize(inn),skipped=summarize(outn),unknown=len(trades)-len(known),by_year={},by_window={})
        wins=counted=0
        for y in years:
            a=[t["net"] for t in known if t["year"]==y and t["allow"][r]];b=[t["net"] for t in known if t["year"]==y and not t["allow"][r]]
            res["by_year"][y]=dict(taken=summarize(a),skipped=summarize(b))
            if len(a)>=10 and len(b)>=10:
                counted+=1;wins+=mean(a)>mean(b)
        for w in sorted({t["window"] for t in trades}):
            a=[t["net"] for t in known if t["window"]==w and t["allow"][r]];b=[t["net"] for t in known if t["window"]==w and not t["allow"][r]]
            res["by_window"][w]=dict(taken=summarize(a),skipped=summarize(b),taken_better=bool(a and b and mean(a)>mean(b)))
        overall=bool(inn and outn and mean(inn)>mean(outn))
        res["a"]=dict(overall_better=overall,years_counted=counted,years_better=wins,ok=overall and counted>=4 and wins*7>=5*counted)
        res["c_both_windows"]=all(v["taken_better"] for v in res["by_window"].values()) and len(res["by_window"])==2
        out[r]=res
    return out

def run_window(name,events,calendar,by,signal_filter):
    from .exploratory_breakout import sequential
    ms=market_series(by,calendar)
    trades={};paths={}
    for pol in ("t20_w10","t20_w7"):
        ts=[];kept={r:[] for r in RULES};allx=[]
        for e in events:
            if e["pattern"]!="uptrend_rebreak" or not signal_filter(e) or e["outcomes"][pol]["status"]!="measured":continue
            s=state_before(ms,e["market"],date.fromisoformat(e["entry_date"]))
            allow={r:(None if s is None else s[r]) for r in RULES}
            ts.append(dict(net=e["outcomes"][pol]["net"],year=int(e["entry_date"][:4]),window=name,allow=allow))
            allx.append(e)
            for r in RULES:
                if allow[r]:kept[r].append(e)
        trades[pol]=ts
        paths[pol]=dict(none=sequential(allx,calendar,pol)["final_multiple"],**{r:sequential(kept[r],calendar,pol)["final_multiple"] for r in RULES})
    # share of sessions each rule says "buy", and index return while it does (reference only)
    ref={}
    for m,(days,st,levels) in ms.items():
        on={r:sum(1 for x in st if x[r])/len(st) for r in RULES}
        grow={r:1.0 for r in RULES}
        for i in range(1,len(days)):
            g=levels[i]/levels[i-1]
            for r in RULES:
                if st[i-1][r]:grow[r]*=g
        ref[m]=dict(share_of_days_buy=on,index_growth_only_buy_days=grow,index_growth_all=levels[-1]/levels[0])
    return trades,paths,ref

def main():
    from . import exploratory_pullback as pb
    from .unseen_test import window_loader,PRICE_END,SIGNAL_END
    results={}
    events,calendar,pos,by=pb.build_events()
    results["2022-08..2026-11"]=run_window("2022-08..2026-11",events,calendar,by,lambda e:e["week"]>SIGNAL_END)
    del events,by
    pb.load=window_loader();pb.END=PRICE_END
    events,calendar,pos,by=pb.build_events()
    results["2020-04..2022-07"]=run_window("2020-04..2022-07",events,calendar,by,lambda e:e["week"]<=SIGNAL_END)
    del events,by
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_in_sample",rules=list(RULES))
    for pol in ("t20_w10","t20_w7"):
        trades=[t for w in results.values() for t in w[0][pol]]
        ev=evaluate(trades)
        paths={w:v[1][pol] for w,v in results.items()}
        combined={k:1.0 for k in ("none",)+RULES}
        for p in paths.values():
            for k in combined:combined[k]*=p[k]
        for r in RULES:
            ev[r]["b_path_better"]=combined[r]>combined["none"]
            ev[r]["works"]=ev[r]["a"]["ok"] and ev[r]["b_path_better"] and ev[r]["c_both_windows"]
        report[pol]=dict(trades=len(trades),rules=ev,paths_by_window=paths,paths_combined=combined)
    report["index_reference"]={w:v[2] for w,v in results.items()}
    report["warning"]=("Pre-registered 2026-12-14; in-sample (unseen data already used). Five rules tested at once. Equal-weight "
        "index is our own proxy, not the official index. Windows are chained; a trade open across the boundary is ignored.")
    Path("research/status/exploratory_market_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps({pol:{r:dict(works=report[pol]["rules"][r]["works"],taken=report[pol]["rules"][r]["taken"],skipped=report[pol]["rules"][r]["skipped"]) for r in RULES} for pol in ("t20_w10","t20_w7")},default=str)[:3000])
if __name__=="__main__":main()
