"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-29 pick one). Owner buys ONE stock; "다음, 1등 뽑기 시험 시작해". Of the signals of one week (all enter
the same open), does a fixed ranking pick a better one than chance? House entry, exit, price rule and cost.
Pools: G owner's golden cross, CG calm golden cross. Rankings, all known at the signal week's close, none tuned:
  CALM lowest 60-session volatility | STRONG highest 26-week return | VOLUME highest turnover multiple (rebreak_volume) | NOTRUN lowest 4-week return
  POP largest earlier rise | EARN latest known quarter: improving > unknown > not improving (many ties)
  OWNER mean of the within-week percentile ranks of POP, VOLUME, NOTRUN, EARN (first rise strong, turnover, not run up, earnings)
Ties: the tied stocks' mean (per week), a random one of them (account).
Skill = net of the first pick minus the mean net of that week's whole pool, one number per week, weeks with >= 3 signals only.
JUDGED: 7 rankings x 2 pools = 14. PASS = in BOTH 2020-04..2022-07 and 2022-08..2026-11 mean net of the first pick > 0 and mean skill > 0, and in 2022-26 the
8-week-block p of skill < .05/14 (research) or <= .019 (owner). USABLE for the owner = PASS and the one-stock account that always buys the first
pick when free ends above its start in both windows (median over 26 start weeks x 8 tie draws). Shown: random pick, top 3, by year. Periods were seen before."""
import json,os,random
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import mean,median
from . import exploratory_discovery as dsc
from . import exploratory_exit_lines as el
from . import exploratory_known_algos as ka
from . import exploratory_next_rule as nr
from . import exploratory_one_stock as one

POOLS=("G","CG");SINGLE={"CALM":lambda r:-r["volatility"],"STRONG":lambda r:r["r26"],"VOLUME":lambda r:r["rebreak_volume"],"NOTRUN":lambda r:-r["r4"],"POP":lambda r:r["pop"],"EARN":lambda r:r["earn"]}
MIX=("POP","VOLUME","NOTRUN","EARN");RANKS=tuple(SINGLE)+("OWNER",);JUDGED=len(POOLS)*len(RANKS);MIN_POOL=3;STARTS=26;DRAWS=8;ALT={}

def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=nr.simulate(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured":ALT[(s[k]["code"],str(s[k]["date"]))]=el.trade(s,k,pos,calendar,"house")[:3]
    return o

def pct(v):
    """Percentile rank 0..1 inside one week; equal values share the middle rank."""
    n=len(v);return [(sum(y<x for y in v)+.5*(sum(y==x for y in v)-1))/(n-1) if n>1 else .5 for x in v]

def scores(pool,rank):
    if rank!="OWNER":return [SINGLE[rank](r) for r in pool]
    p=[pct([SINGLE[m](r) for r in pool]) for m in MIX];return [round(mean(x),9) for x in zip(*p)]

def order(pool,rank):
    """[(score, [rows])] from best to worst, ties together."""
    g=defaultdict(list)
    for s,r in zip(scores(pool,rank),pool):g[s].append(r)
    return [(s,g[s]) for s in sorted(g,reverse=True)]

def top_mean(groups,n):
    """Expected mean net of the first n picks when ties are drawn at random."""
    left=n;tot=0.
    for _,rs in groups:
        k=min(left,len(rs));tot+=k*mean(r["net"] for r in rs);left-=k
        if not left:break
    return tot/(n-left)

def accounts(days,first,seed=47):
    rng=random.Random(seed);out=[]
    for a in range(min(STARTS,len(days))):
        for _ in range(DRAWS):
            eq=1.;free="";op=True;n=0
            for d in days[a:]:
                if d<free or(d==free and not op):continue
                net,free,op=ALT[(rng.choice(first[d])["code"],d)];eq*=1+net;n+=1
            out.append((eq,n))
    e=sorted(x[0] for x in out);return dict(median=median(e),worst=e[0],best=e[-1],below_start=mean(x<1 for x in e),trades=median(x[1] for x in out))

def evaluate(sel,years):
    by=defaultdict(list)
    for r in sel:by[r["entry"]].append(r)
    days=sorted(by);big=[d for d in days if len(by[d])>=MIN_POOL]
    if len(big)<20:return dict(n=len(sel),weeks=len(big))
    out=dict(n=len(sel),weeks_all=len(days),weeks=len(big),pool_median=median(len(by[d]) for d in big),pool_mean=mean(mean(r["net"] for r in by[d]) for d in big),
        best_possible=mean(max(r["net"] for r in by[d]) for d in big),random_account={k:v for k,v in one.summarize([(r["entry"],ALT[(r["code"],r["entry"])]) for r in sel],years).items() if k in("p5","median","p95","below_start")})
    for rank in RANKS:
        o={d:order(by[d],rank) for d in days};rows=[]
        for d in big:
            pick=mean(r["net"] for r in o[d][0][1]);base=mean(r["net"] for r in by[d])
            rows.append(dict(week=by[d][0]["week"],net=pick,skill=pick-base,skill3=top_mean(o[d],3)-base,hit=mean(r["net"]>=.19 for r in o[d][0][1]),win=mean(r["net"]>0 for r in o[d][0][1]),ties=len(o[d][0][1])))
        yr=defaultdict(list)
        for r in rows:yr[r["week"][:4]].append(r["skill"])
        out[rank]=dict(net=mean(r["net"] for r in rows),skill=mean(r["skill"] for r in rows),p_block8=nr.block_p(rows,"skill"),skill_top3=mean(r["skill3"] for r in rows),win=mean(r["win"] for r in rows),
            hit20=mean(r["hit"] for r in rows),ties=mean(r["ties"] for r in rows),by_year={y:mean(v) for y,v in sorted(yr.items())},account=accounts(days,{d:o[d][0][1] for d in days}))
    return out

def verdict(a,b):
    out={}
    for p in POOLS:
        for k in RANKS:
            x,y=a[p].get(k),b[p].get(k)
            if not x or not y:out[f"{p}_{k}"]=None;continue
            ok=all(w["net"]>0 and w["skill"]>0 for w in(x,y));q=y["p_block8"];acc=all(w["account"]["median"]>1 for w in(x,y))
            out[f"{p}_{k}"]=dict(both_positive=ok,p=q,research=ok and q<.05/JUDGED,owner=ok and q<=.019,usable=ok and q<=.019 and acc)
    return out

def save(per,rs,look):
    from .exploratory_earnings import classify
    ka.add_rs(rs);e=sorted(r["entry"] for r in rs);years=(date.fromisoformat(e[-1])-date.fromisoformat(e[0])).days/365.25;g=[r for r in rs if r["golden"]]
    for r in g:r["earn"]={"improving":2,None:1,"not_improving":0}[classify(look(r["code"].split(":")[-1],r["week"].replace("-","")))]
    res={p:evaluate([r for r in g if nr.match(p,r)],years) for p in POOLS};cover=mean(r["earn"]!=1 for r in g)
    Path(f"research/status/exploratory_pick_one_{per}.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",requested_by="owner",
        period=per,earnings_known=cover,results=res,warning="Exposed periods; earnings from DART multi-account data. Not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    print(per,cover,json.dumps(res))

def main():
    from . import dart_multi
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .exploratory_earnings import earnings_lookup
    from .unseen_test import window_loader,SIGNAL_END
    look=earnings_lookup(dart_multi.build(dart_multi.load())[0])
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=nr.week_features;dsc.simulate=simulate
    if os.environ.get("PERIOD")!="2":
        a=window_loader()();save("2020-22",flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END),look);del a
    if os.environ.get("PERIOD")!="1":
        flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
        b=ev.load();save("2022-26",flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30"),look)
if __name__=="__main__":main()
