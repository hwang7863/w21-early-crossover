"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-16): find what separates the bottom-box breakouts that work, like
한국피아이엠 (2026-11-24), from the many that fail. Sample: every confirmed breakout of the owner's rule
(exploratory_breakout.triggers: flat 12-session box >= 30% below the 300-session high, turnover >= 3x the 20-session
average, close above the box high) in common shares; decided at the trigger day's close, entry next session's open;
exit +20% / weekly -10% / 30 sessions, cost 0.5%. Random baseline: the mean net of up to 200 randomly drawn common shares
(20-session turnover >= 1bn) entering the same day the same way; excess = net - that mean.
12 features known at the trigger-day close. Discovery on 2020-04..2022-07 triggers (quintiles, single ranges and pairs,
n >= 150, top 3 by t, no two sharing a feature set), frozen, then tested once on 2022-08..2026-11.
Pass: mean net > 0, mean excess > 0, week-block bootstrap p < 0.05/3."""
import json,math,random
from collections import defaultdict
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean,pstdev
from .exploratory_breakout import triggers,simulate
from .exploratory_fair import common_share
from . import exploratory_discovery as dsc

FEATURES=["surge","log_turnover","day_return","close_vs_box","box_range","drawdown","log_base_turnover",
          "volatility60","r60","upper_wick","turnover_rank","close_vs_ma60"]
STOP=("weekly",.10);MIN_N=150;TOP=3;BASE_LIQ=1e9;BASE_DRAW=200

def trigger_features(s,t,tr):
    if t<61 or t+1>=len(s):return None
    d=s[t];p=s[t-1]
    c=[x["close"] for x in s[t-61:t]];r=[c[i]/c[i-1]-1 for i in range(1,len(c))]
    base=mean(x["turnover"] for x in s[t-20:t])
    rng=d["high"]-d["low"]
    if base<=0 or p["close"]<=0 or d["turnover"]<=0:return None
    return dict(surge=tr["surge"],log_turnover=math.log10(d["turnover"]),day_return=d["close"]/p["close"]-1,
        close_vs_box=d["close"]/tr["box_high"]-1,box_range=tr["box_high"]/tr["box_low"]-1,drawdown=tr["drawdown"],
        log_base_turnover=math.log10(base),volatility60=pstdev(r),r60=p["close"]/s[t-60]["close"]-1,
        upper_wick=(d["high"]-d["close"])/rng if rng>0 else 0.0,close_vs_ma60=d["close"]/mean(c[1:])-1)

def sample(rows,calendar,names,first,last,seed=7):
    pos={d:i for i,d in enumerate(calendar)}
    by=defaultdict(list)
    for x in rows:
        if common_share(x["code"],names.get(x["code"])):by[x["code"]].append(x)
    for v in by.values():v.sort(key=lambda x:x["date"])
    day_turn=defaultdict(list)          # trigger-day turnover rank among all common shares that day
    for code,s in by.items():
        for x in s:day_turn[x["date"]].append(x["turnover"])
    for v in day_turn.values():v.sort()
    from bisect import bisect_left
    out=[]
    for code,s in by.items():
        for tr in triggers(s,first=first):
            t=tr["index"]
            if str(s[t]["date"])>last or not tr["closed_above"]:continue
            f=trigger_features(s,t,tr)
            if not f:continue
            v=day_turn[s[t]["date"]];f["turnover_rank"]=1-bisect_left(v,s[t]["turnover"])/len(v)
            o=simulate(s,t+1,s[t+1]["open"],STOP,pos,calendar)
            if o["status"]!="measured":continue
            out.append(dict(code=code,name=names.get(code),week=str(s[t]["date"]-__import__("datetime").timedelta(days=s[t]["date"].weekday())),
                signal=str(s[t]["date"]),entry=str(s[t+1]["date"]),net=o["net"],**f))
    # random same-day baseline
    rng=random.Random(seed);idx={c:{x["date"]:k for k,x in enumerate(s)} for c,s in by.items()};base={}
    codes=sorted(by)
    for e in sorted({r["entry"] for r in out}):
        d=date.fromisoformat(e);pool=[]
        for c in codes:
            k=idx[c].get(d)
            if k is None or k<20:continue
            s=by[c]
            if mean(x["turnover"] for x in s[k-20:k])>=BASE_LIQ:pool.append((c,k))
        nets=[]
        for c,k in rng.sample(pool,min(BASE_DRAW,len(pool))):
            o=simulate(by[c],k,by[c][k]["open"],STOP,pos,calendar)
            if o["status"]=="measured":nets.append(o["net"])
        base[e]=mean(nets) if nets else None
    out=[r for r in out if base.get(r["entry"]) is not None]
    for r in out:r["random_mean"]=base[r["entry"]];r["excess"]=r["net"]-r["random_mean"]
    return out

def summary(rows):
    if not rows:return dict(n=0)
    return dict(n=len(rows),mean_net=mean(r["net"] for r in rows),mean_excess=mean(r["excess"] for r in rows),
        hit20=sum(r["net"]>=.19 for r in rows)/len(rows),win=sum(r["net"]>0 for r in rows)/len(rows))

def main():
    from .unseen_test import window_loader,SIGNAL_END
    a=window_loader()();train=sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END);del a
    cuts,chosen,ncand=dsc.discover(train,features=FEATURES,min_n=MIN_N)
    for c in chosen:c["train"]=dsc.evaluate(train,c["rule"],cuts)
    kpi_train=summary(train)
    from . import exploratory_events as ev
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();test=sample(b[0],b[1],b[2],"2022-08-01","2026-11-30");del b
    alpha=.05/TOP
    for c in chosen:
        c["holdout"]=h=dsc.evaluate(test,c["rule"],cuts)
        c["passes"]=bool(h.get("n") and h["mean_net"]>0 and h["mean_excess"]>0 and h["p_block"]<alpha)
        c["description"]=dsc.describe(c["rule"],cuts)
    examples=[dict(name=r["name"],signal=r["signal"],net=r["net"],**{f:r[f] for f in FEATURES}) for r in test
              if r["name"] in ("한국피아이엠","하이젠알앤엠","노타","인텔리빅스")]
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_discovery_then_holdout",
        candidates_scored=ncand,train_all_breakouts=kpi_train,holdout_all_breakouts=summary(test),alpha=alpha,
        quintile_cuts=cuts,rules=chosen,owner_examples=examples,
        warning="Discovery on 2020-22 only; 2022-26 used once (breakouts there were seen in earlier owner-rule studies). Not a recommendation.")
    Path("research/status/exploratory_kpi_like_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(dict(train=kpi_train,test=summary(test),rules=[dict(d=c["description"],tr=c["train"].get("mean_excess"),
        ho={k:c["holdout"].get(k) for k in ("n","mean_net","mean_excess","hit_rate","p_block","by_year")},ok=c["passes"]) for c in chosen]),
        ensure_ascii=False,default=str)[:4000])

if __name__=="__main__":main()
