"""PRE-REGISTERED (VALIDATION_PROTOCOL 2027-01-02 all mix). Owner: "새로운 이론이랑 해서 경우의 수 둔 다음에 한번 시험해봐. 여러 가지를 섞어서 해봐야지 ...
최고의 이익을 낼 수 있는 이론과 가설을 찾아야지 ... 신중함을 보여봐".
Every combination of 1 to 4 of these 14 conditions (1,470), all known at the signal week's close, definitions unchanged from their own studies:
  owner:      GOLD golden cross week | RECENT 5w crossed 20w within 4 weeks | EARN profit improving | VOL turnover >= 1.5x | THEME co-moving peers up over 8 weeks
              LEAD sector leader | SETTLE rose 30%+ and gave 30%+ of it back | QUIET 26-week peak 3+ weeks old | BO Minervini breakout (the owner's corrected wording)
  machine:    CALM calm trend
  researcher: GAP profit gap | REACT report answered | ACCUM quiet buying | SHRINK fewer shares
CHOOSE on 2020-04..2024-07 only: eligible = n >= 50, mean net > 0 and mean excess > 0 in BOTH 2020-04..2022-07 and 2022-08..2024-07; ranked by mean excess over its
8-week-block standard error; the top 5 are frozen, skipping one whose trades overlap an already chosen one by more than 80% (Jaccard).
CONFIRM once on 2024-08..2026-11: PASS = n >= 30, mean net > 0, mean excess > 0, 8-week-block p < .05/5 (research) or <= .019 (owner).
LUCK OF THE BEST: over the whole span, how often would the best of ALL combinations with n >= 150 look as good if none had an edge (block bootstrap of the largest
studentized excess)? luck_all is that share for each frozen rule; it must be <= .05 for the word "proven beyond the search".
SKILL OF THE SEARCH: rank correlation between the choosing and the confirming period over all combinations, and what the 10 highest-net combinations of the
choosing period did afterwards. USABLE for an owner who buys one stock: PASS, luck_all <= .05, and in the confirming period the one-stock random-choice account has a
median above 1 and at most 25% of histories below the start. House entry, exits, cost and price rule. All periods were seen in earlier studies of the parts,
so even a PASS only earns a forward-log rule."""
import json
from bisect import bisect_left
from datetime import date,datetime,timedelta,timezone
from itertools import combinations
from pathlib import Path
from . import exploratory_discovery as dsc
from . import exploratory_known_algos as ka
from . import exploratory_next_rule as nr
from . import exploratory_one_stock as one
from . import exploratory_owner_mix as om
from . import exploratory_pick_one as po
from . import exploratory_profit_gap as pg
from . import exploratory_three_ideas as ti

CONDS=("GOLD","RECENT","EARN","VOL","THEME","LEAD","SETTLE","QUIET","BO","CALM","GAP","REACT","ACCUM","SHRINK");MAX=4
COMBOS=[c for k in range(1,MAX+1) for c in combinations(range(len(CONDS)),k)]
SPLIT=("2022-08-01","2024-08-01");TOP=5;BOOT=4000;BLOCK=8;OVERLAP=.80;MIN_A=50;MIN_C=30;MIN_ALL=150

def flags(r):
    return (r["golden"],r["w21"],r["earn"]==1.0,(r["rebreak_volume"] or 0)>=1.5,r["peers8"]>0,r["leader"]==1.0,om.piece("GIVEBACK",r),
        om.piece("QUIET",r),om.tt_bo(r),nr.match("C",r),r["gap"],"REACT" in r["tags"],"ACCUM" in r["tags"],"SHRINK" in r["tags"])

def label(c):return "+".join(CONDS[k] for k in c)

def block_weights(n,boot=BOOT,block=BLOCK,seed=29):
    """boot x n matrix: how often each week is drawn by a circular moving-block resample."""
    import numpy as np
    g=np.random.default_rng(seed);bl=min(block,n);W=np.zeros((boot,n),dtype=np.float32)
    for b in range(boot):
        s=g.integers(0,n,-(-n//bl));W[b]=np.bincount(((s[:,None]+np.arange(bl))%n).ravel(),minlength=n)
    return W

class Table:
    """Weekly sums of excess, net and counts for every combination."""
    def __init__(self,rows):
        import numpy as np
        self.np=np;a=date.fromisoformat(min(r["week"] for r in rows));b=date.fromisoformat(max(r["week"] for r in rows))
        self.weeks=[str(a+timedelta(days=7*k)) for k in range((b-a).days//7+1)];wi={w:k for k,w in enumerate(self.weeks)}
        self.w=np.array([wi[r["week"]] for r in rows]);self.F=np.array([flags(r) for r in rows],dtype=bool)
        ex=np.array([r["excess"] for r in rows]);net=np.array([r["net"] for r in rows]);n=len(self.weeks)
        self.N=np.zeros((n,len(COMBOS)));self.E=self.N.copy();self.R=self.N.copy();self.cache={}
        for j,c in enumerate(COMBOS):
            m=self.mask(c);self.N[:,j]=np.bincount(self.w[m],minlength=n);self.E[:,j]=np.bincount(self.w[m],ex[m],n);self.R[:,j]=np.bincount(self.w[m],net[m],n)
    def mask(self,c):return self.F[:,list(c)].all(1)
    def span(self,a,b):return bisect_left(self.weeks,a),bisect_left(self.weeks,b)
    def stat(self,a,b):
        """n, mean net, mean excess, standard error, p (share of resamples <= 0) per combination for weeks a <= w < b."""
        np=self.np;i,j=self.span(a,b);N,E,R=self.N[i:j],self.E[i:j],self.R[i:j];n=N.sum(0);d=np.maximum(n,1);W=block_weights(j-i)
        bn=W@N;be=W@E;ok=bn>0;m=np.where(ok,be/np.maximum(bn,1),0.);mean=E.sum(0)/d
        return dict(n=n,net=R.sum(0)/d,excess=mean,se=m.std(0),p=((be<=0).sum(0)+1)/(len(W)+1),boot=m)

def luck_of_best(s):
    """Per combination: share of resamples in which the best of all (centred, studentized) is at least as good."""
    import numpy as np
    k=np.where((s["n"]>=MIN_ALL)&(s["se"]>0))[0];out=np.ones(len(s["n"]))
    if len(k):
        best=((s["boot"][:,k]-s["excess"][k])/s["se"][k]).max(1);t=s["excess"][k]/s["se"][k];out[k]=[(np.sum(best>=x)+1)/(len(best)+1) for x in t]
    return out,len(k)

def choose(t,a1,a2,a):
    np=t.np;ok=(a1["n"]>=MIN_A)&(a2["n"]>=MIN_A)&(a1["net"]>0)&(a2["net"]>0)&(a1["excess"]>0)&(a2["excess"]>0)&(a["se"]>0)
    i,j=t.span("0000",SPLIT[1]);early=t.w<j;score=np.where(ok,a["excess"]/np.maximum(a["se"],1e-12),-np.inf);got=[];masks=[]
    for k in np.argsort(-score,kind="stable"):
        if not ok[k] or len(got)==TOP:break
        m=t.mask(COMBOS[k])&early
        if any((m&q).sum()/max(1,(m|q).sum())>OVERLAP for q in masks):continue
        got.append(int(k));masks.append(m)
    return got,int(ok.sum()),score

def ranks(v):
    import numpy as np
    r=np.empty(len(v));r[np.argsort(v,kind="stable")]=np.arange(len(v));return r

def analyse(rows):
    import numpy as np
    t=Table(rows);last="9999";a1=t.stat("0000",SPLIT[0]);a2=t.stat(*SPLIT);a=t.stat("0000",SPLIT[1]);c=t.stat(SPLIT[1],last);full=t.stat("0000",last)
    got,eligible,score=choose(t,a1,a2,a);luck,pool=luck_of_best(full);f=lambda s,k:dict(n=int(s["n"][k]),net=float(s["net"][k]),excess=float(s["excess"][k]),p=float(s["p"][k]))
    line=lambda k:dict(rule=label(COMBOS[k]),y2020_22=f(a1,k),y2022_24=f(a2,k),chosen_on=f(a,k),confirm=f(c,k),whole=f(full,k),luck_all=float(luck[k]))
    def account(k,lo,hi):
        sel=[rows[q] for q in np.where(t.mask(COMBOS[k]))[0] if lo<=rows[q]["week"]<hi]
        if len(sel)<20:return None
        e=sorted(r["entry"] for r in sel);x=one.summarize([(r["entry"],po.ALT[(r["code"],r["entry"])]) for r in sel],max(.1,(date.fromisoformat(e[-1])-date.fromisoformat(e[0])).days/365.25))
        return {q:x[q] for q in("p5","median","p95","below_start","below_half","double","fall_median","trades_per_year")}
    out=[]
    for k in got:
        x=line(k);y=x["confirm"];ok=y["n"]>=MIN_C and y["net"]>0 and y["excess"]>0
        x.update(account_choose=account(k,"0000",SPLIT[1]),account_confirm=account(k,SPLIT[1],last),research=ok and y["p"]<.05/TOP,owner=ok and y["p"]<=.019)
        z=x["account_confirm"];x["usable"]=bool(x["owner"] and x["luck_all"]<=.05 and z and z["median"]>1 and z["below_start"]<=.25);out.append(x)
    both=(a["n"]>=2*MIN_A)&(c["n"]>=MIN_C);corr=float(np.corrcoef(ranks(a["excess"][both]),ranks(c["excess"][both]))[0,1]) if both.sum()>2 else None
    top=[k for k in np.argsort(-np.where(both,a["net"],-np.inf),kind="stable")[:10] if both[k]]
    singles={CONDS[k]:line(j) for j,cc in enumerate(COMBOS) if len(cc)==1 for k in cc}
    known={n:line(COMBOS.index(tuple(sorted(CONDS.index(q) for q in n.split("+"))))) for n in("GOLD+CALM","RECENT+BO","CALM+SHRINK","GOLD+CALM+SHRINK","GOLD+SHRINK","GOLD+GAP","GOLD+EARN+CALM","GOLD+EARN+VOL+THEME")}
    best_whole=[line(k) for k in np.argsort(-np.where((full["n"]>=MIN_ALL)&(full["se"]>0),full["excess"]/np.maximum(full["se"],1e-12),-np.inf),kind="stable")[:10]]
    return dict(rows=len(rows),combinations=len(COMBOS),eligible=eligible,frozen=out,rank_correlation=corr,correlated_over=int(both.sum()),luck_pool=pool,
        highest_net_before=[line(int(k)) for k in top],singles=singles,known=known,best_in_hindsight=best_whole,
        positive_after=float((c["net"][both]>0).mean()) if both.any() else None)

def week_features(b,i):
    f=nr.week_features(b,i)
    if f:f["r52"]=b[i]["close"]/b[i-52]["close"]-1
    return f

def build_gate(rows):
    pg.build_gate(rows);ti.build_gate(rows)

def prepare(data,first,last,look,ttm):
    from .exploratory_reasons import enrich
    rs=enrich(data[0],data[1],data[2],first,last,look);ka.add_rs(rs);cal=data[1]
    for r in rs:
        cap=pg.CAP.get((r["code"],str(cal[bisect_left(cal,date.fromisoformat(r["entry"]))-1])))
        pg.tag(r,ttm(r["code"].split(":")[-1],r["week"]),cap);r["tags"]=ti.TAGS[(r["code"],r["entry"])]
    return rs

def main():
    from . import dart_multi
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .exploratory_earnings import earnings_lookup
    from .unseen_test import window_loader,SIGNAL_END
    rec=dart_multi.build(dart_multi.load())[0];look=earnings_lookup(rec);ttm=pg.ttm_lookup(rec);ti.LOOK=ti.report_lookup(rec);del rec
    flt.build_gate=build_gate;pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.sample=flt.sample;dsc.week_features=week_features;dsc.simulate=ti.simulate
    a=window_loader()();rows=prepare(a,"2020-04-01",SIGNAL_END,look,ttm);del a;print("2020-22",len(rows),flush=True)
    for x in(flt.GATE,pg.CAP,ti.SHARES,ti.TAGS):x.clear()
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();rows+=prepare(b,"2022-08-01","2026-11-30",look,ttm);del b;print("all",len(rows),flush=True)
    res=analyse(rows)
    Path("research/status/exploratory_all_mix.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",requested_by="owner",
        **res,warning="Exposed periods; 1,470 combinations searched. Not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    print(json.dumps({k:res[k] for k in("eligible","frozen","rank_correlation","positive_after")},ensure_ascii=False))
if __name__=="__main__":main()
