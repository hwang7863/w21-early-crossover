"""Pre-registered proof test (see VALIDATION_PROTOCOL 2026-12-13): walk-forward rule choice plus random-stock baseline.
Exploratory; uses research.exploratory_pullback events (owner's weekly patterns, earnings by receipt date)."""
import json,random
from itertools import combinations
from collections import defaultdict
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean
from .exploratory_pullback import build_events,STOPS
from .exploratory_breakout import simulate,sequential

FILTERS={"leader":lambda e:e["kind"]=="leader","attention":lambda e:bool(e["attention"]),
    "earnings_improving":lambda e:e["earnings"]=="improving","market_up":lambda e:e.get("index_above_ma100") is True,
    "volume_rebound":lambda e:e["volume_rebound"] is True}
PATTERNS=("uptrend_rebreak","bottom_first");POLICIES=("t20_w7","t20_w10")
TEST_YEARS=(2024,2025,2026);MIN_TRAIN=30;REPS=2000

def rules():
    out=[]
    for p in PATTERNS:
        for r in range(0,4):
            for fs in combinations(sorted(FILTERS),r):
                for pol in POLICIES:out.append((p,fs,pol))
    return out

def matches(e,rule):
    p,fs,pol=rule
    return e["pattern"]==p and all(FILTERS[f](e) for f in fs) and e["outcomes"][pol]["status"]=="measured"

def stats(nets):
    if not nets:return dict(n=0)
    return dict(n=len(nets),mean=mean(nets),profit_share=mean(x>0 for x in nets),target_share=mean(x>=.19 for x in nets),worst=min(nets))

def walk_forward(events,rule_list):
    chosen=[];oos=[]
    for y in TEST_YEARS:
        start=f"{y}-01-01";end=f"{y}-12-31"
        best=None
        for rule in rule_list:
            # train trades must have finished before the test year starts (no outcome look-ahead)
            tr=[e["outcomes"][rule[2]]["net"] for e in events if e["entry_date"]<start and matches(e,rule) and e["exit_date"]<start]
            if len(tr)<MIN_TRAIN:continue
            m=mean(tr)
            if best is None or m>best[0]:best=(m,len(tr),rule)
        if not best:continue
        rule=best[2]
        te=[e for e in events if start<=e["entry_date"]<=end and matches(e,rule)]
        chosen.append(dict(year=y,rule=dict(pattern=rule[0],filters=list(rule[1]),policy=rule[2]),train_mean=best[0],train_n=best[1],
            test=stats([e["outcomes"][rule[2]]["net"] for e in te])))
        oos+= [dict(e,policy=rule[2]) for e in te]
    return chosen,oos

def baseline(oos,by,calendar,pos,reps=REPS,seed=11):
    """Same market, same entry open, same exits, random stock. Returns p-values for the mean and the compounded path."""
    rng=random.Random(seed)
    dix={c:{x["date"]:k for k,x in enumerate(s)} for c,s in by.items()}
    on=defaultdict(list)
    for c,m in dix.items():
        for d in m:on[(c.split(":")[0],d)].append(c)
    cache={}
    def outcome(c,d,pol):
        key=(c,d,pol)
        if key not in cache:
            s=by[c];k=dix[c][d];cache[key]=simulate(s,k,s[k]["open"],STOPS[pol],pos,calendar)
        return cache[key]
    actual=[e["outcomes"][e["policy"]]["net"] for e in oos]
    act_seq=sequential([dict(e,outcomes={"p":e["outcomes"][e["policy"]]}) for e in oos],calendar,"p")["final_multiple"]
    better_mean=better_seq=0;means=[];seqs=[]
    for _ in range(reps):
        sims=[]
        for e in oos:
            d=date.fromisoformat(e["entry_date"]);pool=on.get((e["market"],d)) or []
            o=None
            for _try in range(5):
                if not pool:break
                o=outcome(rng.choice(pool),d,e["policy"])
                if o["status"]=="measured":break
            if not o or o["status"]!="measured":continue
            sims.append(dict(e,outcomes={"p":o}))
        m=mean(x["outcomes"]["p"]["net"] for x in sims);means.append(m)
        sq=sequential(sims,calendar,"p")["final_multiple"];seqs.append(sq)
        better_mean+=m>=mean(actual);better_seq+=sq>=act_seq
    means.sort();seqs.sort()
    return dict(reps=reps,actual_mean=mean(actual),random_mean_median=means[len(means)//2],p_mean=(better_mean+1)/(reps+1),
        actual_compounded=act_seq,random_compounded_median=seqs[len(seqs)//2],p_compounded=(better_seq+1)/(reps+1))

def main():
    events,calendar,pos,by=build_events()
    for e in events:
        # exit date of each policy's trade, to keep training outcomes strictly before the test year
        s=by[e["code"]];k={x["date"]:i for i,x in enumerate(s)}[date.fromisoformat(e["entry_date"])]
        last=max((o.get("sessions",30) for o in e["outcomes"].values() if o["status"]=="measured"),default=30)
        e["exit_date"]=str(s[min(k+last,len(s)-1)]["date"])
    rule_list=rules()
    chosen,oos=walk_forward(events,rule_list)
    nets=[e["outcomes"][e["policy"]]["net"] for e in oos]
    by_year={y:stats([e["outcomes"][e["policy"]]["net"] for e in oos if e["entry_date"].startswith(str(y))]) for y in TEST_YEARS}
    base=baseline(oos,by,calendar,pos) if oos else None
    s=stats(nets)
    verdict=dict(
        a_mean_positive=bool(s.get("mean",0)>0 and sum((v.get("mean") or 0)>0 for v in by_year.values())>=2),
        b_profit_share_over_half=bool(s.get("profit_share",0)>.5),
        c_beats_random_mean=bool(base and base["p_mean"]<.05),
        d_beats_random_compounded=bool(base and base["p_compounded"]<.05))
    verdict["proven"]=all(verdict.values())
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_test",rules_considered=len(rule_list),
        walk_forward=chosen,out_of_sample=s,out_of_sample_by_year=by_year,random_baseline=base,verdict=verdict,
        warning="Pre-registered 2026-12-13. Walk-forward on 2024-2026 with choices from earlier data only. Earnings unverified, current companies only. Not a recommendation.")
    out=Path("research/status/exploratory_proof_adjusted.json")
    out.write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(dict(verdict=verdict,oos=s,by_year=by_year,base=base,chosen=chosen),ensure_ascii=False,default=str)[:3000])
if __name__=="__main__":main()
