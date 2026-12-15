"""PRE-REGISTERED multi-position test (VALIDATION_PROTOCOL 2026-12-15): split money across N signals at once.
Portfolio of N slots; each new position gets (current value / N) at the open; daily marks at closes; cash at 0%.
Compared with the same rules on random same-market stocks entered on the same days (200 repetitions)."""
import json,random
from collections import defaultdict
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import median
from .exploratory_breakout import simulate,COST

YEAR=245;REPS=200;SLOTS=(1,5,10)

def make_trade(series,k,o,cal_pos,code,surge,market):
    i=cal_pos[series[k]["date"]];s=o["sessions"]
    return dict(code=code,market=market,surge=surge,i=i,exit_i=i+s,net=o["net"],entry=series[k]["open"],
        closes=[x["close"] for x in series[k:k+s+1]])

def portfolio(trades,days,n):
    """trades sorted by (i, -surge). Returns daily equity list (start 1.0) over range(days)."""
    by_day=defaultdict(list)
    for t in trades:by_day[t["i"]].append(t)
    cash=1.0;open_=[];eq=[];last=1.0
    for i in range(days):
        open_=[p for p in open_ if p["t"]["exit_i"]>=i]          # slots freed the session after an exit
        for t in by_day.get(i,()):
            if len(open_)>=n:break
            alloc=min(cash,last/n)
            if alloc<=1e-9:break
            cash-=alloc;open_.append(dict(t=t,alloc=alloc,done=False))
        val=0.0
        for p in open_:
            t=p["t"]
            if i==t["exit_i"]:
                if not p["done"]:cash+=p["alloc"]*(1+t["net"]);p["done"]=True
            elif not p["done"]:
                val+=p["alloc"]*t["closes"][i-t["i"]]/t["entry"]
        last=cash+val;eq.append(last)
    return eq

def summarize(eq,days_list):
    mdd=0;peak=eq[0]
    for v in eq:peak=max(peak,v);mdd=max(mdd,1-v/peak)
    roll=[eq[t+YEAR]/eq[t]-1 for t in range(len(eq)-YEAR)]
    roll_sorted=sorted(roll)
    years={}
    for d,v in zip(days_list,eq):years.setdefault(d.year,[v,v]);years[d.year][1]=v
    prev=None;yr={}
    for y in sorted(years):
        start=prev if prev is not None else years[y][0];yr[y]=years[y][1]/start-1;prev=years[y][1]
    return dict(final=eq[-1],max_drawdown=mdd,one_year_success=(sum(r>0 for r in roll)/len(roll)) if roll else None,
        one_year_worst5=roll_sorted[int(len(roll_sorted)*.05)] if roll else None,one_year_median=median(roll) if roll else None,years=yr)

def run_window(events,calendar,by,pos,keep,first_day,last_day,pol,reps=REPS,seed=7):
    sel=[e for e in events if e["pattern"]=="uptrend_rebreak" and keep(e) and e["outcomes"][pol]["status"]=="measured"]
    dix={c:{x["date"]:k for k,x in enumerate(s)} for c,s in by.items()}
    start=pos[min(date.fromisoformat(e["entry_date"]) for e in sel)]
    end=max(pos[date.fromisoformat(e["entry_date"])]+e["outcomes"][pol]["sessions"] for e in sel)
    def shift(t):return dict(t,i=t["i"]-start,exit_i=t["exit_i"]-start)
    actual=sorted((shift(make_trade(by[e["code"]],dix[e["code"]][date.fromisoformat(e["entry_date"])],e["outcomes"][pol],pos,e["code"],e["surge"],e["market"])) for e in sel),
        key=lambda t:(t["i"],-t["surge"]))
    days=end-start+1;days_list=[calendar[start+i] for i in range(days)]
    out={"signals":len(sel),"first":str(days_list[0]),"last":str(days_list[-1])}
    for n in SLOTS:out[f"N{n}"]=dict(actual=summarize(portfolio(actual,days,n),days_list))
    on=defaultdict(list)
    for c,m in dix.items():
        for d in m:on[(c.split(":")[0],d)].append(c)
    from .exploratory_pullback import STOPS
    cache={};rng=random.Random(seed);rand={n:[] for n in SLOTS}
    for _ in range(reps):
        ts=[]
        for t in actual:
            d=calendar[t["i"]+start];pool=on.get((t["market"],d)) or []
            for _try in range(5):
                if not pool:break
                c=rng.choice(pool);key=(c,d)
                if key not in cache:
                    s=by[c];k=dix[c][d];o=simulate(s,k,s[k]["open"],STOPS[pol],pos,calendar)
                    cache[key]=shift(make_trade(s,k,o,pos,c,t["surge"],t["market"])) if o["status"]=="measured" else None
                if cache[key]:ts.append(dict(cache[key],surge=t["surge"]));break
        ts.sort(key=lambda t:(t["i"],-t["surge"]))
        for n in SLOTS:rand[n].append(summarize(portfolio(ts,days,n),days_list))
    for n in SLOTS:
        r=rand[n];finals=sorted(x["final"] for x in r);succ=sorted(x["one_year_success"] or 0 for x in r)
        a=out[f"N{n}"]["actual"]
        out[f"N{n}"]["random"]=dict(final_median=median(finals),final_95=finals[int(len(finals)*.95)],
            p_final=(sum(f>=a["final"] for f in finals)+1)/(len(finals)+1),one_year_success_median=median(succ),
            max_drawdown_median=median(x["max_drawdown"] for x in r))
        out[f"N{n}"]["a_beats_random"]=out[f"N{n}"]["random"]["p_final"]<.05
        out[f"N{n}"]["b_one_year"]=(a["one_year_success"] or 0)>max(.60,out[f"N{n}"]["random"]["one_year_success_median"])
    from .exploratory_user_exits import index_trend
    tr=index_trend([x for s in by.values() for x in s],calendar);ref={}
    for m,(dl,lv) in tr.items():
        ref[m]=lv[min(start+days-1,len(lv)-1)]/lv[start]-1
    out["equal_weight_index"]=ref
    return out

def main():
    from . import exploratory_pullback as pb
    from .unseen_test import window_loader,PRICE_END,SIGNAL_END
    res={}
    for label,setup,keep in (("2022-08..2026-11",None,lambda e:e["week"]>SIGNAL_END),("2020-04..2022-07","A",lambda e:e["week"]<=SIGNAL_END)):
        if setup:pb.load=window_loader();pb.END=PRICE_END
        ev,cal,pos,by=pb.build_events()
        res[label]={pol:run_window(ev,cal,by,pos,keep,None,None,pol) for pol in ("t20_w10","t20_w7")}
        del ev,by
    verdict={}
    for n in (5,10):
        for pol in ("t20_w10","t20_w7"):
            ws=[res[w][pol][f"N{n}"] for w in res]
            verdict[f"N{n}|{pol}"]=dict(a=all(w["a_beats_random"] for w in ws),b=all(w["b_one_year"] for w in ws))
            verdict[f"N{n}|{pol}"]["proven"]=verdict[f"N{n}|{pol}"]["a"] and verdict[f"N{n}|{pol}"]["b"]
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_in_sample",slots=SLOTS,reps=REPS,
        windows=res,verdict=verdict,warning="In-sample (unseen data used earlier). Cash earns 0%. Equal-weight index is our proxy. Not a recommendation.")
    Path("research/status/exploratory_portfolio_split_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(verdict))
if __name__=="__main__":main()
