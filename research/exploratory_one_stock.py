"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-26 one stock). Owner: "여태까지 시험하고 평가했던 모든 것들이 다시 다 뒤집어서 한 종목으로 다시
시작해봐 ... 복리로 ... 1억에서 뭐 6천만 원 넣고 4천만 원은 이제 물탈 준비를 하거나".
Every entry rule that needs prices only and can run in both windows, judged as an account that holds ONE stock at a time and compounds.
When free, it buys one random signal of the next signal day (a stop or gap sale at the open frees the money for that same open).
Money plans (share of the account): full = 100%; p60 = 60%, the other 40% stays cash; add_stop = 60%, and the 40% is added once at -7% from the
first price, target counted from the average cost, weekly stop -10% from the FIRST price; add_nostop = same without any stop (30 sessions);
late = full, bought one session later. Targets 20% (house, judged) and 15% (shown). Same session touching the add price and the target: add
first and no target that day. 0.5% cost. 1,000 histories each; the owner's own choice is not modelled.
PASS (full, +20%): in BOTH windows the median final account > 1 and above the ALL median, at most 25% of histories end below the start, and
2022-26 mean excess log growth per trade has 8-week-block p < .05/16 (research) or <= .019 (owner). Then late must also end above 1 (median)
in both windows. Plans are compared for the passing rules (or, if none, for all) by median final, 5% worst final and worst fall. 2022-26 was seen before."""
import json,math,os,random
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_hw_cross as hw
from . import exploratory_known_algos as ka
from . import exploratory_next_rule as nr
from .exploratory_breakout import COST,HOLD
from .exploratory_pullback import patterns
from .weekly import week_end

RULES=("ALL","REBREAK","BOTTOM","W21","G","C","QPC","CG","TT","TT_BO","HW520","MBC","HWC","XA","XA_BO","ST2","WIN26")
SHARE=.6;ADD_AT=.07;STOP=.10;RUNS=1000;TARGETS=(.20,.15);PLANS=("full","p60","add_stop","add_nostop","late");ALT={};PATTERN={}

def week_features(b,i):
    f=hw.week_features(b,i)
    if f:
        if id(b) not in PATTERN:PATTERN[id(b)]=(b,{k:p for k,p,_ in patterns(b)})
        f["pattern"]=PATTERN[id(b)][1].get(i)
    return f

def match(n,r):
    if n=="REBREAK":return r["pattern"]=="uptrend_rebreak"
    if n=="BOTTOM":return r["pattern"]=="bottom_first"
    if n=="W21":return r["w21"]
    if n=="QPC":return r["weeks_since_peak"]>=3 and r["volatility"]<=nr.LOWVOL_CUT
    if n in("TT","ST2","WIN26"):return ka.match(n,r)
    if n in("XA","XA_BO"):return hw.match(n,r)
    return nr.match(n,r)

def trade(s,k,pos,calendar,target,first=1.0,add=0.0,stop=True):
    """(net on the whole account, exit date, sold at the open) or None. Timing rules as exploratory_breakout.simulate."""
    entry=s[k]["open"];shares=first/entry;cash=1-first;spent=first
    def armed(j):
        x=s[j];i=pos[x["date"]];nx=calendar[i+1] if i+1<len(calendar) else None
        return stop and (nx is None or week_end(nx)!=week_end(x["date"])) and x["close"]<=entry*(1-STOP)
    def out(j,p,o):return cash+shares*p*(1-COST)-1,str(s[j]["date"]),o
    def fill(j,start):
        nonlocal shares,cash,spent
        x=s[j];lim=entry*(1-ADD_AT)
        if not add or spent>first or x["low"]>lim:return False
        shares+=add/(lim if start else min(lim,x["open"]));cash-=add;spent+=add;return True
    fill(k,True);pend=armed(k)
    for j in range(k+1,min(k+1+HOLD,len(s))):
        x=s[j]
        if pos.get(x["date"])!=pos.get(s[j-1]["date"],-9)+1:return None
        tp=spent/shares*(1+target)/(1-COST)
        if pend or x["open"]>=tp:return out(j,x["open"],True)
        if not fill(j,False) and x["high"]>=tp:return out(j,tp,False)
        if j==k+HOLD:return out(j,x["close"],False)
        pend=armed(j)
    return None

def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=nr.simulate(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured":
        a={}
        for t in TARGETS:
            f=trade(s,k,pos,calendar,t);a["full",t]=f;a["p60",t]=f and (f[0]*SHARE,)+f[1:]
            a["add_stop",t]=trade(s,k,pos,calendar,t,SHARE,1-SHARE);a["add_nostop",t]=trade(s,k,pos,calendar,t,SHARE,1-SHARE,False)
            late=k+1<len(s) and pos.get(s[k+1]["date"])==pos[s[k]["date"]]+1
            a["late",t]=trade(s,k+1,pos,calendar,t) if late else None
        ALT[(s[k]["code"],str(s[k]["date"]))]=(a,str(s[k+1]["date"]) if k+1<len(s) else None)
    return o

def account(byday,days,rng):
    eq=peak=1.0;dd=0.;n=run=lose=0;free="";op=True
    for d in days:
        if d<free or(d==free and not op):continue
        net,free,op=rng.choice(byday[d]);eq*=1+net;n+=1;run=run+1 if net<=0 else 0;lose=max(lose,run);peak=max(peak,eq);dd=max(dd,1-eq/peak)
    return eq,dd,n,lose

def summarize(tr,years,seed=43,runs=RUNS):
    byday=defaultdict(list)
    for d,t in tr:byday[d].append(t)
    days=sorted(byday);rng=random.Random(seed);h=[account(byday,days,rng) for _ in range(runs)];nets=[t[0] for _,t in tr]
    c=[sorted(x[i] for x in h) for i in range(4)];q=lambda i,p:c[i][int(p*(runs-1))]
    return dict(signals=len(tr),signal_days=len(days),mean_net=mean(nets),win=mean(x>0 for x in nets),worst=min(nets),trades_per_year=q(2,.5)/years,
        p5=q(0,.05),p25=q(0,.25),median=q(0,.5),p95=q(0,.95),below_start=mean(x<1 for x in c[0]),below_half=mean(x<=.5 for x in c[0]),
        double=mean(x>=2 for x in c[0]),fall_median=q(1,.5),fall_p95=q(1,.95),losing_run_median=q(3,.5),losing_run_p95=q(3,.95))

def save(per,rs):
    ka.add_rs(rs);e=sorted(r["entry"] for r in rs);years=(date.fromisoformat(e[-1])-date.fromisoformat(e[0])).days/365.25;res={};byd=defaultdict(list)
    for r in rs:r["lg"]=math.log(max(1e-6,1+r["net"]));byd[r["entry"]].append(r["lg"])
    avg={d:mean(v) for d,v in byd.items()}
    for r in rs:r["lgx"]=r["lg"]-avg[r["entry"]]
    for n in RULES:
        sel=[r for r in rs if match(n,r)]
        if len(sel)<20:res[n]=dict(n=len(sel));continue
        res[n]=dict(n=len(sel),mean_log=mean(r["lg"] for r in sel),mean_log_excess=mean(r["lgx"] for r in sel),p_block8=None if n=="ALL" else nr.block_p(sel,"lgx"))
        for t in TARGETS:
            for p in PLANS:
                tr=[(nx if p=="late" else r["entry"],a[p,t]) for r in sel for a,nx in [ALT[(r["code"],r["entry"])]] if a[p,t]]
                res[n][f"{p}_{int(t*100)}"]=summarize(tr,years)
    Path(f"research/status/exploratory_one_stock_{per}.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered_exploratory",requested_by="owner",period=per,years=years,results=res,
        warning="Booked equity only; random choice among signals; exposed periods. Not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    print(per,json.dumps(res))

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    hw._kwf=nr.week_features;pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=week_features;dsc.simulate=simulate
    if os.environ.get("PERIOD")!="2":
        a=window_loader()();save("2020-22",flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END));del a
    if os.environ.get("PERIOD")!="1":
        PATTERN.clear();flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
        b=ev.load();save("2022-26",flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30"))
if __name__=="__main__":main()
