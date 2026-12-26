"""DESCRIPTIVE (VALIDATION_PROTOCOL 2026-12-26 target). Owner: "그럼 15프로로 낮출까? 한종목 그럼성공률이높아질까?"
Same entries, weekly -10% stop and 30 sessions; only the target changes: 10 / 15 / 20 / 30%. For CG, C, HW520, TT_BO: win rate, mean
net, mean gain and loss, sessions held, and the 10-slot account over 500 random buying orders. No pass/fail; the house +20% stays.
PERIOD=1 (2020-22) or 2 (2022-26) runs one window; without it both."""
import json,os
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_known_algos as ka
from . import exploratory_next_rule as nr
from . import exploratory_practical as pr

GROUPS=("CG","C","HW520","TT_BO");TARGETS=(.10,.15,.20,.30);ALT={}

def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=nr.simulate(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured":
        d=ALT[(s[k]["code"],str(s[k]["date"]))]={}
        for t in TARGETS:
            q=nr._sim(s,k,entry,stop,pos,calendar,target=t)
            if q["status"]=="measured":d[t]=(q["net"],str(s[k+q["sessions"]]["date"]),q["sessions"])
    return o

def describe(sig):
    out={};sig=[r for r in sig if len(ALT[(r["code"],r["entry"])])==len(TARGETS)]
    for t in TARGETS:
        rows=[dict(r,net=a[0],exit=a[1],held=a[2]) for r in sig for a in [ALT[(r["code"],r["entry"])][t]]]
        if not rows:continue
        g=[r["net"] for r in rows if r["net"]>0];l=[r["net"] for r in rows if r["net"]<=0]
        out[str(t)]=dict(n=len(rows),win=len(g)/len(rows),mean_net=mean(r["net"] for r in rows),mean_gain=mean(g) if g else None,mean_loss=mean(l) if l else None,
            hit=mean(r["net"]>=t-1e-9 for r in rows),sessions=mean(r["held"] for r in rows),account=pr.spread(rows))
    return out

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=nr.week_features;dsc.simulate=simulate
    only=os.environ.get("PERIOD")
    if only!="2":
        a=window_loader()();save("2020-22",flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END));del a
    if only!="1":
        flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
        b=ev.load();save("2022-26",flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30"))

def save(per,rs):
    ka.add_rs(rs);res={g:describe([r for r in rs if nr.match(g,r)]) for g in GROUPS}
    Path(f"research/status/exploratory_target_{per}.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="descriptive",
        requested_by="owner",period=per,results=res,warning="Descriptive, exposed period. Not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    print(per,json.dumps(res))
if __name__=="__main__":main()
