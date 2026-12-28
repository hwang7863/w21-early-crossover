"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-28 not extended). Owner on a stock from our list: "사실 많이오른자리이긴함", and "점점 좁혀갈수있다는
희망이보이는데?". Does leaving out stocks that ALREADY ROSE by the signal week's close improve the owner's golden cross week (G) or the calm golden
cross (CG)? Three cuts, round numbers fixed before any result (signal-week data only, no look-ahead):
  W10  signal week's own rise <= +10%      M20  4-week rise <= +20%      E15  close <= 15% above the 20-week average
House exits, owner price rule, same sample as exploratory_one_stock. 2 parents x 3 cuts = 6 judged.
PASS: in BOTH windows the kept trades have mean net > 0, mean excess > 0 and a higher mean net than the dropped ones; and in 2022-26 the kept-minus-
dropped difference has 8-week-block p < .05/6 (research) or <= .019 (owner). Shown, not judged: one-stock account (full, +20%) of parent and kept.
The live record (449 trades, two weeks) suggested the idea; both windows were used by earlier studies."""
import json,os,random
from collections import defaultdict
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_known_algos as ka
from . import exploratory_next_rule as nr
from . import exploratory_one_stock as one

PARENTS=("G","CG");CUTS={"W10":("r1",1.10),"M20":("r4",1.20),"E15":("ext20",1.15)}

def week_features(b,i):
    f=nr.week_features(b,i)
    if f:
        c=[x["close"] for x in b[i-19:i+1]];f.update(r1=c[-1]/c[-2],ext20=c[-1]/mean(c))
    return f

def kept(cut,r):
    k,lim=CUTS[cut];return r[k]<=lim

def diff_p(a,b,seed=29,boot=nr.BOOT,block=nr.BLOCK):
    """Share of circular moving-block resamples of weeks where mean net of a (kept) <= mean net of b (dropped)."""
    byw=defaultdict(lambda:[0.,0,0.,0])
    for j,rows in((0,a),(2,b)):
        for r in rows:x=byw[r["week"]];x[j]+=r["net"];x[j+1]+=1
    lo,hi=date.fromisoformat(min(byw)),date.fromisoformat(max(byw));z=[0.,0,0.,0]
    v=[byw.get(str(lo+timedelta(days=7*k)),z) for k in range((hi-lo).days//7+1)];n=len(v);bl=min(block,n);rng=random.Random(seed);le=0
    for _ in range(boot):
        s=[0.,0,0.,0]
        for _ in range(-(-n//bl)):
            j=rng.randrange(n)
            for q in range(bl):
                x=v[(j+q)%n]
                for m in range(4):s[m]+=x[m]
        le+=not(s[1] and s[3] and s[0]/s[1]>s[2]/s[3])
    return (le+1)/(boot+1)

def account(rows,years):
    tr=[(r["entry"],t) for r in rows for t in [one.ALT[(r["code"],r["entry"])][0]["full",.20]] if t];return one.summarize(tr,years) if len(tr)>=20 else None

def save(per,rs):
    ka.add_rs(rs);e=sorted(r["entry"] for r in rs);years=(date.fromisoformat(e[-1])-date.fromisoformat(e[0])).days/365.25;res={}
    for p in PARENTS:
        sel=[r for r in rs if nr.match(p,r)];res[p]=dict(parent=nr.stats(sel),account=account(sel,years),cuts={})
        for c in CUTS:
            a=[r for r in sel if kept(c,r)];b=[r for r in sel if not kept(c,r)]
            res[p]["cuts"][c]=dict(kept=nr.stats(a),dropped=nr.stats(b),diff_p=diff_p(a,b) if a and b else None,account=account(a,years))
    Path(f"research/status/exploratory_not_extended_{per}.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered_exploratory",requested_by="owner",period=per,results=res,warning="Exposed periods. Not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    print(per,json.dumps(res))

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=week_features;dsc.simulate=one.simulate
    if os.environ.get("PERIOD")!="2":
        a=window_loader()();save("2020-22",flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END));del a
    if os.environ.get("PERIOD")!="1":
        flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
        b=ev.load();save("2022-26",flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30"))
if __name__=="__main__":main()
