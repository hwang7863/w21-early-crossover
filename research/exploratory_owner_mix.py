"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-22): owner "여기서 내 가설을 뭘 넣고 빼고를 너가 확률적으로 계산해서 더
수익률이 좋아지는 거를 찾아보면 되겠네". Start from the Minervini breakout (exploratory_known_algos TT_BO) and try adding
owner-hypothesis pieces or removing Minervini pieces. Same sample/exits/price rule as known_algos (+ earn/leader/peers8 from
exploratory_reasons.enrich).
ADD (owner's points):  W21 5w line above 20w and crossed it within the last 4 weeks (①)
                       EARN operating profit improving (실적) | LEADER sector leader (⑥가) | THEME 8-week median of co-moving
                       peers > 0 (③) | GIVEBACK prior rise >= 30% and >= 30% of it given back (②) | VOL3 turnover >= 3x (④)
                       QUIET 26-week peak 3+ weeks old (③ 잠잠)
REMOVE (Minervini):    noRS (RS >= 70) | noHIGH (close >= 0.75 x 52w high) | noVOL (turnover >= 1.5x) | noSTACK (10w > 30w, close > 10w)
Selection on 2020-04..2022-07 only: greedy from TT_BO, at most 3 steps; each step takes the change with the highest mean
excess among those with n >= 300 and keeps it only if it lifts mean excess by >= 0.2%p. Frozen, then 2022-08..2026-11 once.
Pass: frozen rule has mean net > 0 and excess > 0 in both periods, 2022-26 week-block p < 0.01, and 2022-26 excess above
TT_BO's. Single-change results in 2022-26 are reported for reading only (not used to choose)."""
import json
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_known_algos as ka

ADD=("W21","EARN","LEADER","THEME","GIVEBACK","VOL3","QUIET");REMOVE=("noRS","noHIGH","noVOL","noSTACK")
MIN_N=300;STEP=.002;MAX_STEPS=3
_kwf=ka.week_features
def week_features(b,i):
    f=_kwf(b,i)
    if not f:return f
    c=[x["close"] for x in b];m=lambda k,n:sum(c[k-n+1:k+1])/n
    above=lambda k:m(k,5)>m(k,20)
    f["w21"]=above(i) and any(above(k) and not above(k-1) for k in range(i-3,i+1))
    return f

def tt_bo(r,drop=()):
    c=r["close"]
    ok=c>r["ma30"] and c>r["ma40"] and r["ma30"]>r["ma40"] and r["ma40"]>r["ma40_4"] and c>=1.3*r["lo52"]
    if "noSTACK" not in drop:ok=ok and r["ma10"]>r["ma30"] and c>r["ma10"]
    if "noHIGH" not in drop:ok=ok and c>=.75*r["hi52"]
    if "noRS" not in drop:ok=ok and r["rs"]>=70
    ok=ok and c>r["high6"]
    if "noVOL" not in drop:ok=ok and (r["rebreak_volume"] or 0)>=1.5
    return ok

def piece(name,r):
    if name=="W21":return r["w21"]
    if name=="EARN":return r["earn"]==1.0
    if name=="LEADER":return r["leader"]==1.0
    if name=="THEME":return r["peers8"]>0
    if name=="GIVEBACK":return r["pop"]>=.30 and (1+r["pop"])*r["pullback"]/r["pop"]>=.30
    if name=="VOL3":return (r["rebreak_volume"] or 0)>=3
    if name=="QUIET":return r["weeks_since_peak"]>=3
    raise ValueError(name)

def matches(r,rule):
    drop=[x for x in rule if x in REMOVE]
    return tt_bo(r,drop) and all(piece(x,r) for x in rule if x in ADD)

def select(rows):
    rule=();path=[];cur=ka.stats([r for r in rows if matches(r,rule)])
    for _ in range(MAX_STEPS):
        tried=[]
        for x in ADD+REMOVE:
            if x in rule:continue
            s=ka.stats([r for r in rows if matches(r,rule+(x,))])
            if s.get("n",0)>=MIN_N:tried.append((s["mean_excess"],x,s))
        if not tried:break
        ex,x,s=max(tried)
        path.append(dict(step=len(path)+1,tried={t[1]:dict(n=t[2]["n"],mean_excess=t[0],mean_net=t[2]["mean_net"]) for t in tried},best=x,kept=ex>=cur["mean_excess"]+STEP))
        if ex<cur["mean_excess"]+STEP:break
        rule+=(x,);cur=s
    return rule,path

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev, dart_multi
    from . import price_adjustment as pa
    from .exploratory_reasons import enrich
    from .exploratory_earnings import earnings_lookup
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.sample=flt.sample;dsc.week_features=week_features
    look=earnings_lookup(dart_multi.build(dart_multi.load())[0])
    a=window_loader()();train=enrich(a[0],a[1],a[2],"2020-04-01",SIGNAL_END,look);del a
    ka.add_rs(train)
    rule,path=select(train)
    singles={x:{} for x in ADD+REMOVE}
    for x in singles:singles[x]["2020-22"]=ka.stats([r for r in train if matches(r,(x,))])
    res={"2020-22":dict(tt_bo=ka.stats([r for r in train if matches(r,())]),frozen=ka.stats([r for r in train if matches(r,rule)]))};del train
    flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();test=enrich(b[0],b[1],b[2],"2022-08-01","2026-11-30",look);del b
    ka.add_rs(test)
    res["2022-26"]=dict(tt_bo=ka.stats([r for r in test if matches(r,())]),frozen=ka.stats([r for r in test if matches(r,rule)]))
    for x in singles:singles[x]["2022-26"]=ka.stats([r for r in test if matches(r,(x,))])
    a,b=res["2020-22"]["frozen"],res["2022-26"]["frozen"]
    passes=bool(rule and a.get("n") and b.get("n") and a["mean_net"]>0 and a["mean_excess"]>0 and b["mean_net"]>0 and b["mean_excess"]>0
                and b["p_block"]<.01 and b["mean_excess"]>res["2022-26"]["tt_bo"]["mean_excess"])
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",requested_by="owner",
        frozen_rule=["TT_BO",*rule],selection_path=path,results=res,singles=singles,passes=passes,
        warning="Selected on 2020-22 only; 2022-26 used once for the frozen rule (seen in earlier studies of other rules). Not a recommendation.")
    Path("research/status/exploratory_owner_mix.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(report["frozen_rule"],passes,{k:{m:v[m] for m in ("n","mean_net","mean_excess","p_block")} for k,v in res["2022-26"].items() if v.get("n")})
if __name__=="__main__":main()
