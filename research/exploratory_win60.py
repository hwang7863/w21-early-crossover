"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-22): owner "승리할 확률이 60-70프로는 되야 너가 추천하는걸 믿고 내가투자할수있지"
then "웅 시험해". Research only: the house exits (+20% / weekly -10% / 30 sessions) stay unless the owner changes them.
Grid of exits on the same entries (known_algos sample, next open, owner price rule, 0.5% cost):
  target +5/+7/+10/+15/+20%; weekly-close stop -5/-7/-10/-15% (sold next open) or none; hold 10/20/30 sessions.
Win = net > 0. Groups: HW520 (TT_BO + W21), TT_BO (Minervini breakout), W21 (5w crossed above 20w within 4 weeks).
Selection per group on 2020-04..2022-07 only: among combos with win rate >= 60%, the highest mean net (none -> report so).
Test once on 2022-08..2026-11. PASS: win rate >= 60% and mean net > 0 in both periods, and 2022-26 week-block bootstrap
P(mean net <= 0) < 0.05/3 (연구 기준) / <= 0.019 (사장님 기준). Also reported: days to +20% for the house exits."""
import json
from array import array
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean,median
from . import exploratory_discovery as dsc
from . import exploratory_owner_mix as om
from . import exploratory_known_algos as ka
from .exploratory_breakout import COST
from .exploratory_albatross import block_p
from .weekly import week_end

TARGETS=(.05,.07,.10,.15,.20);STOPS=(.05,.07,.10,.15,None);HOLDS=(10,20,30);MAXH=30
GROUPS={"HW520":lambda r:om.tt_bo(r) and r["w21"],"TT_BO":lambda r:om.tt_bo(r),"W21":lambda r:r["w21"]}
PATH={}

def pack(s,k,pos,calendar):
    """o,h,l,c,weekend flag for days k..k+30 (fewer at the data end); None on a calendar gap."""
    a=array("d")
    for j in range(k,min(k+1+MAXH,len(s))):
        x=s[j]
        if j>k and pos.get(x["date"])!=pos.get(s[j-1]["date"])+1:return None
        i=pos[x["date"]];nxt=calendar[i+1] if i+1<len(calendar) else None
        a.extend((float(x["open"]),float(x["high"]),float(x["low"]),float(x["close"]),1.0 if nxt is None or week_end(nxt)!=week_end(x["date"]) else 0.0))
    return a

def run_exit(a,target,stop,hold):
    """Same order as exploratory_breakout.simulate: entry-day weekly close can arm the stop; next days: pending stop at open,
    gap over target at open, target intraday, time exit at close. Returns (net, sessions, reason) or None if too short."""
    n=len(a)//5;e=a[0];tp=e*(1+target)/(1-COST)
    if n<hold+1:return None
    net=lambda p:p/e*(1-COST)-1
    pending=stop is not None and a[4]==1.0 and a[3]<=e*(1-stop)
    for j in range(1,hold+1):
        o,h,l,c,we=a[5*j:5*j+5]
        if pending:return (net(o),j,"target_gap" if o>=tp else "stop")
        if o>=tp:return (net(o),j,"target_gap")
        if h>=tp:return (tp/e*(1-COST)-1,j,"target")
        if j==hold:return (net(c),j,"time")
        pending=stop is not None and we==1.0 and c<=e*(1-stop)

_orig=dsc.simulate
def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=_orig(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured":
        a=pack(s,k,pos,calendar)
        if a is not None and abs(a[0]-float(entry))<1e-9:PATH[s[k]["code"],str(s[k]["date"])]=a
    return o

def key(t,s,h):return f"t{int(t*100)}_s{'none' if s is None else int(s*100)}_h{h}"

def grid(rows):
    out={}
    for t in TARGETS:
        for s in STOPS:
            for h in HOLDS:
                v=[(r["week"],x) for r in rows for x in [run_exit(r["path"],t,s,h)] if x]
                if not v:out[key(t,s,h)]=dict(n=0);continue
                nets=[x[0] for _,x in v]
                out[key(t,s,h)]=dict(target=t,stop=s,hold=h,n=len(v),mean_net=mean(nets),win_rate=sum(x>0 for x in nets)/len(v),
                    hit_target=sum(x[2].startswith("target") for _,x in v)/len(v),mean_loss=mean([x for x in nets if x<=0] or [0]),
                    mean_gain=mean([x for x in nets if x>0] or [0]),worst=min(nets),_weeks=[(w,x[0]) for w,x in v])
    return out

def days_to_target(rows):
    d=[x[1] for r in rows for x in [run_exit(r["path"],.20,.10,30)] if x and x[2].startswith("target")]
    return dict(n=len(d),median=median(d) if d else None,mean=mean(d) if d else None,
                by_bucket={b:sum(lo<=x<=hi for x in d) for b,(lo,hi) in {"1-5":(1,5),"6-10":(6,10),"11-20":(11,20),"21-30":(21,30)}.items()})

def prepare(rows):
    ka.add_rs(rows)
    for r in rows:r["path"]=PATH.get((r["code"],r["entry"]))
    return [r for r in rows if r["path"] is not None]

def public(g):return {k:{m:v for m,v in x.items() if not m.startswith("_")} for k,x in g.items()}

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=om.week_features;dsc.simulate=simulate
    a=window_loader()();s=prepare(flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END));del a
    train={g:[r for r in s if f(r)] for g,f in GROUPS.items()};del s;PATH.clear()
    flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2019,1,2),date(2026,11,30),date(2026,11,30)
    b=ev.load();s=prepare(flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30"));del b
    test={g:[r for r in s if f(r)] for g,f in GROUPS.items()};del s;PATH.clear()
    res={}
    for g in GROUPS:
        tr=grid(train[g]);te=grid(test[g])
        ok=[(x["mean_net"],k) for k,x in tr.items() if x.get("n",0)>=100 and x["win_rate"]>=.60]
        chosen=max(ok)[1] if ok else None
        verdict=None
        if chosen:
            a_,b_=tr[chosen],te[chosen];p=block_p(b_["_weeks"]) if b_.get("n") else None
            base=a_["win_rate"]>=.60 and a_["mean_net"]>0 and b_.get("n",0)>0 and b_["win_rate"]>=.60 and b_["mean_net"]>0
            verdict=dict(chosen=chosen,train={m:a_[m] for m in ("n","mean_net","win_rate","hit_target","mean_gain","mean_loss","worst")},
                test={m:b_.get(m) for m in ("n","mean_net","win_rate","hit_target","mean_gain","mean_loss","worst")},p_test=p,
                passes_research=bool(base and p is not None and p<.05/3),passes_owner=bool(base and p is not None and p<=.019))
        best_win={p_:max(((x["win_rate"],k) for k,x in gg.items() if x.get("n",0)>=100 and x["mean_net"]>0),default=(None,None))
                  for p_,gg in (("2020-22",tr),("2022-26",te))}
        res[g]=dict(n={"2020-22":len(train[g]),"2022-26":len(test[g])},verdict=verdict,best_win_with_positive_mean=best_win,
            house={"2020-22":public(tr)[key(.2,.1,30)],"2022-26":public(te)[key(.2,.1,30)]},
            days_to_20={"2020-22":days_to_target(train[g]),"2022-26":days_to_target(test[g])},
            grid={"2020-22":public(tr),"2022-26":public(te)})
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",requested_by="owner",results=res,
        warning="Research only; house exits unchanged. 2022-26 was seen in earlier studies of other rules. Not a recommendation.")
    Path("research/status/exploratory_win60.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print({g:(v["verdict"] or {}).get("chosen") for g,v in res.items()})
if __name__=="__main__":main()
