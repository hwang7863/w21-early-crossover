"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-25): owner "더좋은가설과 법칙을찾아봐 성공해야해".
Why these four: every condition that ever passed a check contains 'calm' (low 60-session volatility), and HW520's known weakness
is deep losses in wild stocks. No earlier study put calm on the Minervini/HW520 breakout, re-checked calm + golden cross under
the owner's price rule, or let a model rank all measurements with only past data.
Sample, entry, exit, price rule as exploratory_known_algos (next open; +20% / weekly -10% / 30 sessions; 0.5% cost).
JUDGED (4):
  CG   calm trend (volatility <= LOWVOL_CUT, 20w slope >= SLOPE_CUT; frozen 2026-12-15) AND the owner's golden cross week
       (5w line rises above both 10w and 20w; exploratory_gc_combo.golden). Looked good after the fact on 2026-12-20, so a pass
       here is a robustness check, NOT fresh proof.
  HWC  HW520 AND volatility <= LOWVOL_CUT          (never run before)
  MBC  Minervini breakout TT_BO AND volatility <= LOWVOL_CUT   (never run before)
  RANK each week the 5 highest scores of a walk-forward model (mean of the weekly ranks of a ridge regression and a boosted
       tree, FEATS as within-week percentiles, target = excess). Refitted every half-year on rows whose week is at least 49
       days before the half-year starts, so no trade used in training is still open. Settings fixed here, not tuned.
PASS: CG/HWC/MBC mean net > 0 and mean excess > 0 in both 2020-04..2022-07 and 2022-08..2026-11; RANK mean excess > 0 in
2021-07..2022-07 and mean net > 0 and mean excess > 0 in 2022-08..2026-11 (one falling year cannot be asked for net > 0).
All: 2022-26 luck check p < 0.05/4 (research) or <= 0.019 (owner). The luck check resamples 8-WEEK blocks (trades last up to
6 weeks, so single weeks are not independent); the older single-week p is shown for comparison with earlier studies.
And the 2022-26 excess must beat the plain parent: CG > calm trend alone, HWC > HW520, MBC > TT_BO.
REPORTED ONLY: parents, by year, hit20, loss sizes, and a 10-slot account (10% of equity per slot, new signals in order of
relative strength, or model score) against 200 accounts buying random sample stocks on the same days.
2022-26 has been inspected in many earlier studies; a pass here still needs the forward log."""
import json,random
from collections import defaultdict
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_known_algos as ka
from . import exploratory_owner_mix as om
from .exploratory_gc_combo import golden
from .signal_fields import LOWVOL_CUT,SLOPE_CUT

JUDGED=("CG","HWC","MBC","RANK");PARENT={"CG":"C","HWC":"HW520","MBC":"TT_BO"}
ALPHA=.05/len(JUDGED);OWNER_P=.019;BLOCK=8;BOOT=4000;SLOTS=10;RANDOM_ACCOUNTS=200;TOP=5;PURGE=49
FEATS=dsc.FEATURES+["rs","to_hi52","to_high6","from_lo52","ma10_30","ma30_40","slope_40w","r4","r12"]
_kw=om.week_features
SESSIONS={}

def week_features(b,i):
    f=_kw(b,i)
    if not f:return f
    c=[x["close"] for x in b]
    f.update(golden=golden(b,i),to_hi52=c[i]/f["hi52"],to_high6=c[i]/f["high6"],from_lo52=c[i]/f["lo52"],ma10_30=f["ma10"]/f["ma30"],
        ma30_40=f["ma30"]/f["ma40"],slope_40w=f["ma40"]/f["ma40_4"],r4=c[i]/c[i-4],r12=c[i]/c[i-12])
    return f

_sim=dsc.simulate
def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=_sim(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured":SESSIONS[(s[k]["code"],str(s[k]["date"]))]=str(s[k+o["sessions"]]["date"])
    return o

def match(name,r):
    calm=r["volatility"]<=LOWVOL_CUT
    if name=="ALL":return True
    if name=="C":return calm and r["slope_20w"]>=SLOPE_CUT
    if name=="G":return r["golden"]
    if name=="CG":return match("C",r) and r["golden"]
    if name=="TT_BO":return om.tt_bo(r)
    if name=="HW520":return om.tt_bo(r) and r["w21"]
    if name=="MBC":return calm and om.tt_bo(r)
    if name=="HWC":return calm and om.tt_bo(r) and r["w21"]
    if name=="RANK":return r.get("top",False)
    raise ValueError(name)

def block_p(rows,field="excess",block=BLOCK,seed=17):
    """Share of circular moving-block resamples (over every week from first to last, empty weeks included) with mean <= 0."""
    byw=defaultdict(lambda:[0.0,0])
    for r in rows:
        x=byw[r["week"]];x[0]+=r[field];x[1]+=1
    a,b=date.fromisoformat(min(byw)),date.fromisoformat(max(byw))
    weeks=[str(a+timedelta(days=7*k)) for k in range((b-a).days//7+1)];n=len(weeks)
    v=[byw[w] if w in byw else [0.0,0] for w in weeks];rng=random.Random(seed);bl=min(block,n);le=0
    for _ in range(BOOT):
        s=m=0
        for _ in range(-(-n//bl)):
            j=rng.randrange(n)
            for q in range(bl):
                x=v[(j+q)%n];s+=x[0];m+=x[1]
        le+=(s<=0)
    return (le+1)/(BOOT+1)

def stats(rows):
    if not rows:return dict(n=0)
    net=[r["net"] for r in rows];loss=[x for x in net if x<=0];win=[x for x in net if x>0];yrs=defaultdict(list)
    for r in rows:yrs[r["entry"][:4]].append(r)
    return dict(n=len(rows),weeks=len({r["week"] for r in rows}),mean_net=mean(net),mean_excess=mean(r["excess"] for r in rows),win_rate=len(win)/len(net),
        hit20_rate=sum(x>=.19 for x in net)/len(net),mean_win=mean(win) if win else None,mean_loss=mean(loss) if loss else None,worst=min(net),
        p_block8=block_p(rows),p_week=dsc.block_p(rows)[0],
        by_year={y:dict(n=len(v),mean_net=mean(r["net"] for r in v),mean_excess=mean(r["excess"] for r in v)) for y,v in sorted(yrs.items())})

def percentiles(rows):
    import numpy as np
    byw=defaultdict(list)
    for k,r in enumerate(rows):byw[r["week"]].append(k)
    raw=np.array([[float(r[f] or 0) for f in FEATS] for r in rows]);X=np.zeros_like(raw)
    for ix in byw.values():
        if len(ix)>1:X[ix]=raw[ix].argsort(0,kind="stable").argsort(0,kind="stable")/(len(ix)-1)-.5
    return X

def half_years(first,last):
    out=[];y,m=int(first[:4]),1 if first[5:7]<"07" else 7
    while f"{y}-{m:02d}-01"<=last:
        a=f"{y}-{m:02d}-01";y,m=(y,7) if m==1 else (y+1,1);out.append((a,f"{y}-{m:02d}-01"))
    return out

def rank_model(rows,first="2021-07-01"):
    """Adds score and top to rows of weeks >= first. Training rows end PURGE days before each half-year."""
    import numpy as np
    from sklearn.linear_model import Ridge
    from sklearn.ensemble import HistGradientBoostingRegressor
    X=percentiles(rows);y=np.array([r["excess"] for r in rows]);w=np.array([r["week"] for r in rows]);folds=[]
    for a,b in half_years(first,max(w)):
        cut=str(date.fromisoformat(a)-timedelta(days=PURGE));tr=w<=cut;te=(w>=a)&(w<b)
        if not te.any() or tr.sum()<5000:continue
        m1=Ridge(alpha=100.0).fit(X[tr],y[tr])
        m2=HistGradientBoostingRegressor(max_depth=4,learning_rate=.05,max_iter=200,min_samples_leaf=500,random_state=7).fit(X[tr],y[tr])
        ix=np.where(te)[0];p1,p2=m1.predict(X[ix]),m2.predict(X[ix]);byw=defaultdict(list)
        for q,k in enumerate(ix):byw[w[k]].append(q)
        for qs in byw.values():
            qs=np.array(qs);s=p1[qs].argsort().argsort()+p2[qs].argsort().argsort()
            for q,z in zip(qs,s):rows[ix[q]]["score"]=float(z)
            for q in qs[np.argsort(-s,kind="stable")][:TOP]:rows[ix[q]]["top"]=True
        folds.append(dict(test=a,train_n=int(tr.sum()),test_n=int(te.sum()),
            ridge={f:round(float(c),4) for f,c in sorted(zip(FEATS,m1.coef_),key=lambda t:-abs(t[1]))[:6]}))
    return folds

def account(rows,key):
    """10 slots, 10% of current (booked) equity per new trade; one position per stock; exit books on its own date."""
    byday=defaultdict(list)
    for r in rows:byday[r["entry"]].append(r)
    eq=1.0;peak=1.0;mdd=0;held={};done=0
    def close(until):
        nonlocal eq,peak,mdd,done
        for c,(x,pnl) in sorted(held.items(),key=lambda t:t[1][0]):
            if x<until:eq+=pnl;peak=max(peak,eq);mdd=max(mdd,1-eq/peak);del held[c];done+=1
    for d in sorted(byday):
        close(d)
        for r in sorted(byday[d],key=key):
            if len(held)>=SLOTS:break
            if r["code"] not in held:held[r["code"]]=(r["exit"],eq/SLOTS*r["net"])
    close("9999")
    return dict(final=eq,max_drawdown=mdd,trades=done)

def account_vs_random(sig,pool,key):
    if not sig:return None
    a=account(sig,key);rng=random.Random(23);days=defaultdict(int);byday=defaultdict(list)
    for r in sig:days[r["entry"]]+=1
    for r in pool:
        if r["entry"] in days:byday[r["entry"]].append(r)
    fin=[]
    for _ in range(RANDOM_ACCOUNTS):
        pick=[r for d,n in days.items() for r in rng.sample(byday[d],min(n,len(byday[d])))]
        fin.append(account(pick,lambda r:r["code"])["final"])
    fin.sort()
    return dict(a,random_median=fin[len(fin)//2],random_p95=fin[int(.95*len(fin))],beats_random=sum(a["final"]>x for x in fin)/len(fin))

def judge(res):
    out={}
    for n in JUDGED:
        a,b=res["2020-22"][n],res["2022-26"][n]
        if not a.get("n") or not b.get("n"):out[n]=dict(research=False,owner=False,why="no trades");continue
        ok=a["mean_excess"]>0 and b["mean_net"]>0 and b["mean_excess"]>0 and (n=="RANK" or a["mean_net"]>0)
        beats=n not in PARENT or b["mean_excess"]>res["2022-26"][PARENT[n]]["mean_excess"]
        out[n]=dict(signs_ok=bool(ok),beats_parent=bool(beats),p=b["p_block8"],research=bool(ok and beats and b["p_block8"]<ALPHA),owner=bool(ok and beats and b["p_block8"]<=OWNER_P))
    return out

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=week_features;dsc.simulate=simulate
    a=window_loader()();s1=flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END);del a
    flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();s2=flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30");del b
    rows=s1+s2;ka.add_rs(rows)
    for r in rows:r["exit"]=SESSIONS[(r["code"],r["entry"])]
    folds=rank_model(rows)
    names=("ALL","C","G","TT_BO","HW520")+JUDGED;res={};acct={}
    for per,rs in (("2020-22",s1),("2022-26",s2)):
        res[per]={n:stats([r for r in rs if match(n,r)]) for n in names}
        if per=="2020-22":res[per]["ALL_from_2021-07"]=stats([r for r in rs if r["week"]>="2021-07-01"])
        acct[per]={n:account_vs_random([r for r in rs if match(n,r)],rs,(lambda r:(-r["score"],r["code"])) if n=="RANK" else (lambda r:(-r["rs"],r["code"])))
            for n in names if n!="ALL"}
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",requested_by="owner",alpha=ALPHA,
        verdict=judge(res),results=res,account_10_slots=acct,model_folds=folds,
        warning="2022-26 was inspected in many earlier studies; CG was first noticed after the fact. Booked equity only (no daily marking). Not a recommendation.")
    Path("research/status/exploratory_next_rule.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(report["verdict"]))
    for per,v in res.items():
        for n,x in v.items():
            if x.get("n"):print(per,n,x["n"],*(f"{m}={x[m]:.4f}" for m in ("mean_net","mean_excess","win_rate","hit20_rate","p_block8","p_week")),acct[per].get(n))
if __name__=="__main__":main()
