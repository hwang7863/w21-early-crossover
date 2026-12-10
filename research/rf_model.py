"""Exploratory W21-RF v0.1. No order execution; no validated forecasts."""
import json,math,re
from pathlib import Path
from collections import defaultdict
from statistics import mean
from datetime import datetime,timezone
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

# VALIDATION_PROTOCOL.md section 6. Test months are labelled by the signal month; the 2025-2026 holdout is already exposed.
PERIODS={"development":("2021-12","2023-12"),"validation":("2024-01","2024-12"),"holdout_exposed":("2025-01","2026-11")}
def period_of(month):
    for name,(a,b) in PERIODS.items():
        if a<=month<=b:return name
    return "outside_research_window"
def selection_metrics(selected):
    """Descriptive metrics of the positive-EV subset; equal unit stake per event, not a capital-constrained portfolio."""
    if not selected:return dict(positive_ev_count=0,positive_ev_realized_mean=None,positive_ev_hit_rate=None,positive_ev_win_rate=None,positive_ev_payoff_ratio=None,positive_ev_unit_stake_drawdown=None)
    nets=[d["net"] for d in selected]
    wins=[x for x in nets if x>0];losses=[x for x in nets if x<0]
    peak=equity=0.0;mdd=0.0
    for d in sorted(selected,key=lambda d:d["exit"]):
        equity+=d["net"];peak=max(peak,equity);mdd=max(mdd,peak-equity)
    return dict(positive_ev_count=len(selected),positive_ev_realized_mean=mean(nets),positive_ev_hit_rate=mean(d["y"] for d in selected),positive_ev_win_rate=len(wins)/len(nets),positive_ev_payoff_ratio=(mean(wins)/-mean(losses)) if wins and losses else None,positive_ev_unit_stake_drawdown=mdd)
def score(ps):
    if not ps:return dict(n=0)
    def loss(d):
        p=max(1e-12,min(1-1e-12,d["p"]))
        return -d["y"]*math.log(p)-(1-d["y"])*math.log(1-p)
    bins=[]
    for i in range(10):
        a=[d for d in ps if min(9,int(d["p"]*10))==i]
        if a:bins.append(dict(bin=i,count=len(a),predicted=mean(d["p"] for d in a),observed=mean(d["y"] for d in a)))
    return dict(n=len(ps),brier=mean((d["p"]-d["y"])**2 for d in ps),log_loss=mean(loss(d) for d in ps),mean_probability=mean(d["p"] for d in ps),actual_hit_rate=mean(d["y"] for d in ps),all_events_realized_mean=mean(d["net"] for d in ps),calibration=bins,**selection_metrics([d for d in ps if d["ev"]>0]))
MODELS={"RF00":[],"RF01":[0,1],"RF02":[2],"RF03":[0,1,2]}
def evaluate(events,hold,target,market=False):
    models=dict(MODELS)
    if market:models.update(RF04=[3,4],RF05=[2,3,4],RF06=[0,1,2,3,4])
    key=f"{hold}_{target}"
    pool=[];missing=0;unresolved=0
    for d in events:
        if d["medium"]!=21 or d["phase"]!="cross" or not d["base"]:continue
        e=d.get("target_horizons",{}).get(key,{})
        try:
            x=[float(d["drawdown"]),float(d["rebound"]),math.log(float(d["turnover_ratio"]))]
            if market:
                m=d.get("market_context") or {}
                x.extend([float(m["return4"]),float(m["breadth"])])
            if not all(math.isfinite(v) for v in x):raise ValueError()
        except (ValueError,TypeError,KeyError):missing+=1;continue
        if e.get("status")!="measured":unresolved+=1;continue
        pool.append(dict(week=d["week"],exit=e["exit_date"],x=x,y=int(e["reason"] in ("target","target_gap")),net=e["net"]))
    months=defaultdict(list)
    for d in pool:months[d["week"][:7]].append(d)
    predictions=defaultdict(list);folds=[]
    for month,test in sorted(months.items()):
        cutoff=month+"-01"
        train=[d for d in pool if d["week"]<cutoff and d["exit"]<cutoff]
        if len(train)<100 or min(sum(d["y"] for d in train),sum(1-d["y"] for d in train))<10:continue
        y=np.array([d["y"] for d in train])
        base=float(y.mean())
        g=mean(d["net"] for d in train if d["y"])
        f=mean(d["net"] for d in train if not d["y"])
        fold=dict(month=month,train=len(train),test=len(test),models={})
        for name,cols in models.items():
            if cols:
                a=np.array([d["x"] for d in train])[:,cols]
                b=np.array([d["x"] for d in test])[:,cols]
                scaler=StandardScaler().fit(a)
                model=LogisticRegression(C=1.0,solver="lbfgs",max_iter=1000).fit(scaler.transform(a),y)
                probs=model.predict_proba(scaler.transform(b))[:,1]
                fold["models"][name]=dict(coefficients=model.coef_[0].tolist(),intercept=float(model.intercept_[0]),means=scaler.mean_.tolist(),scales=scaler.scale_.tolist())
            else:
                probs=[base]*len(test)
                fold["models"][name]=dict(base_rate=base)
            for d,p in zip(test,probs):
                p=float(p);predictions[name].append(dict(p=p,y=d["y"],net=d["net"],ev=p*g+(1-p)*f,month=month,exit=d["exit"]))
        folds.append(fold)
    scores={name:score(ps) for name,ps in predictions.items()}
    period_scores={period:{name:score([d for d in ps if period_of(d["month"])==period]) for name,ps in predictions.items()} for period in PERIODS}
    return dict(market_proxy=market,hold=hold,target=target,eligible_measured=len(pool),missing_features=missing,unresolved_outcomes=unresolved,folds=folds,scores=scores,period_scores=period_scores)
def main():
    p=Path("research/status")
    src=json.loads((p/"exploratory_full.json").read_text())
    events=[]
    for file in sorted(p.glob("exploratory_full_*.json")):
        if re.fullmatch(r"exploratory_full_\d{4}\.json",file.name):events.extend(json.loads(file.read_text()))
    keys=[(d["code"],d["week"],d["medium"]) for d in events]
    if len(keys)!=len(set(keys)) or len(events)!=src["event_count"]:raise ValueError("Event source mismatch; rerun full study")
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),source_checked_at=src["checked_at_utc"],event_count=len(events),status="exploratory_only",models=MODELS,features=["drawdown","rebound","log_turnover_ratio"],min_train=100,min_each_class=10,regularization_C=1.0,comparisons=[evaluate(events,h,t) for h in (15,20,30) for t in (20,30)],warning="Measured complete-feature cohort only; unresolved outcomes and missing features can bias results. Raw prices, overlapping events, hypothetical fills; no verified sectors or earnings. Positive EV subset is descriptive, not portfolio returns; unit_stake_drawdown is the peak-to-trough fall of summed unit-stake event returns ordered by exit date (1.0 = one full position lost), ignoring capital limits and overlap. period_scores split test months by VALIDATION_PROTOCOL periods. All inspected history is exploratory. No live recommendations.")
    report["market_comparisons"]=[evaluate(events,h,t,market=True) for h in (15,20,30) for t in (20,30)]
    report["market_features"]=["four-week compounded equal-weight raw weekly return","current weekly fraction rising"]
    report["market_warning"]="Not official index returns; observed tradable universe only. RF00-03 repeated on matched complete market cohort. Unknown market context excluded and counted; no hard market filter."
    (p/"rf_model.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main()
