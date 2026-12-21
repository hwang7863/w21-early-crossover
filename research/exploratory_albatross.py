"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-22): owner "알바트로스 손절 시험해봐".
Stop rules attributed to 알바트로스(성필규) in a public summary of his book (not verified against the original):
  sell the day the 5-day line breaks; at -5% from the buy price sell half; at -10% sell the rest.
Same entries for every policy: the discovery sample (liquid common shares, every week, next-session open), with the
owner's price rule (raw close >= 3,000 won and market cap >= 100bn won on the signal day). +20% target and 30 sessions
everywhere; 0.5% round-trip cost per sold part; stop-first when a bar touches both a stop and the target.
Policies (one simulator, checked from the entry day on):
  base      weekly close <= -10% -> next open (current house rule)
  alb_stops intraday -5% sells half, -10% sells the rest (gap below a level -> that open)
  alb_full  alb_stops + daily close below its 5-day average -> rest at next open
  ma5_only  daily close below its 5-day average -> next open
Cohorts: all, and quiet_peak_calm (weeks_since_peak >= 3 & volatility <= frozen cut; reasons v2 pass).
Periods: 2020-04..2022-07 and 2022-08..2026-11. A policy beats base if its mean net is higher in BOTH periods and the
paired difference in 2022-26 has week-block bootstrap p < 0.05 (all cohort). Exploratory: 2022-26 was seen before."""
import json,random
from collections import defaultdict
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from .exploratory_breakout import HOLD,COST
from .weekly import week_end

TARGET=.20;QP_VOL=0.022981147348793876;QP_WEEKS=3
POLICIES=("base","alb_stops","alb_full","ma5_only");BOOT=2000

def sim(series,k,entry,pos,calendar,policy):
    """Net return and reason for one policy; series[k] is the entry day (bought at its open)."""
    tp=entry*(1+TARGET)/(1-COST)
    left=1.0;parts=[];pending=False;half_done=False
    def net(price):return price/entry*(1-COST)-1
    def sell(frac,price,why):
        nonlocal left
        parts.append((frac,net(price),why));left-=frac
    def result(j,why):
        return dict(status="measured",net=sum(f*n for f,n,_ in parts),sessions=j-k,reason=why,
                    parts=[w for _,_,w in parts])
    for j in range(k,min(k+1+HOLD,len(series))):
        x=series[j]
        if j>k and pos.get(x["date"])!=pos.get(series[j-1]["date"])+1:return dict(status="unresolved_gap")
        o,h,l,c=x["open"],x["high"],x["low"],x["close"]
        if j>k:
            if pending:
                sell(left,o,"target_gap" if o>=tp else ("ma5" if policy in ("alb_full","ma5_only") else "weekly_stop"))
                return result(j,parts[-1][2])
            if o>=tp:sell(left,o,"target_gap");return result(j,"target_gap")
        if policy in ("alb_stops","alb_full"):
            s5,s10=entry*.95,entry*.90
            if not half_done and l<=s5:
                sell(.5,min(o,s5) if j>k else s5,"stop5");half_done=True
            if l<=s10:
                sell(left,min(o,s10) if j>k else s10,"stop10");return result(j,"stop10")
        if h>=tp:sell(left,tp,"target");return result(j,"target")
        if j==k+HOLD:sell(left,c,"time");return result(j,"time")
        if policy=="base":
            i=pos[x["date"]];nxt=calendar[i+1] if i+1<len(calendar) else None
            if (nxt is None or week_end(nxt)!=week_end(x["date"])) and c<=entry*.90:pending=True
        if policy in ("alb_full","ma5_only") and j>=4:
            if c<sum(series[m]["close"] for m in range(j-4,j+1))/5:pending=True
    return dict(status="incomplete_horizon")

OUT={}
_orig=dsc.simulate
def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=_orig(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured":
        res={p:sim(s,k,entry,pos,calendar,p) for p in POLICIES}
        OUT[s[k]["code"],str(s[k]["date"])]=res if all(r["status"]=="measured" for r in res.values()) else None
    return o

def block_p(diffs):
    """Week-block bootstrap: share of resamples with mean paired difference <= 0."""
    byw=defaultdict(list)
    for w,d in diffs:byw[w].append(d)
    weeks=list(byw);rng=random.Random(7)
    if not weeks:return None
    le=0
    for _ in range(BOOT):
        ws=[rng.choice(weeks) for _ in weeks];n=sum(len(byw[w]) for w in ws)
        le+=sum(sum(byw[w]) for w in ws)/max(1,n)<=0
    return (le+1)/(BOOT+1)

def summarize(rows):
    out={}
    for p in POLICIES:
        v=[r["alt"][p] for r in rows]
        if not v:out[p]=dict(n=0);continue
        nets=[x["net"] for x in v]
        out[p]=dict(n=len(v),mean_net=mean(nets),win_rate=sum(n>0 for n in nets)/len(v),loss_rate=sum(n<0 for n in nets)/len(v),
            target_rate=sum("target" in x["reason"] for x in v)/len(v),mean_sessions=mean(x["sessions"] for x in v),
            worst=min(nets),avg_win=mean([n for n in nets if n>0] or [0]),avg_loss=mean([n for n in nets if n<0] or [0]))
        if p!="base":
            d=[(r["week"],r["alt"][p]["net"]-r["alt"]["base"]["net"]) for r in rows]
            out[p]["diff_vs_base"]=mean(x for _,x in d);out[p]["p_block"]=block_p(d)
    return out

def attach(sample):
    rows=[]
    for r in sample:
        a=OUT.get((r["code"],r["entry"]))
        if a:rows.append(dict(week=r["week"],name=r.get("name"),qp=r["weeks_since_peak"]>=QP_WEEKS and r["volatility"]<=QP_VOL,alt=a))
    return rows

def judge(res):
    verdict={}
    for p in POLICIES[1:]:
        a=res["2020-22"]["all"][p];b=res["2022-26"]["all"][p];base_a=res["2020-22"]["all"]["base"];base_b=res["2022-26"]["all"]["base"]
        verdict[p]=bool(a["mean_net"]>base_a["mean_net"] and b["mean_net"]>base_b["mean_net"] and b["p_block"]<.05)
    return verdict

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.simulate=simulate
    res={}
    a=window_loader()();s=flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END);del a
    rows=attach(s);del s
    res["2020-22"]={"all":summarize(rows),"quiet_peak_calm":summarize([r for r in rows if r["qp"]])};del rows
    OUT.clear();flt.GATE.clear()
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();s=flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30");del b
    rows=attach(s);del s
    res["2022-26"]={"all":summarize(rows),"quiet_peak_calm":summarize([r for r in rows if r["qp"]])}
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",requested_by="owner",
        source_of_rules="public blog summary of 성필규 『돈을 이기는 법』; original text not checked",
        policies={"base":"+20% / weekly close -10% / 30 sessions","alb_stops":"+20% / -5% half, -10% rest / 30",
                  "alb_full":"alb_stops + close below 5-day average -> next open","ma5_only":"+20% / close below 5-day average -> next open / 30"},
        price_rule=dict(min_price=flt.MIN_PRICE,min_cap_won=flt.MIN_CAP),results=res,beats_base=judge(res),
        warning="Same entries for all policies. 2022-26 was inspected in earlier studies. Not a recommendation.")
    Path("research/status/exploratory_albatross.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(dict(beats=report["beats_base"],res={k:{p:{m:round(x[m],4) if isinstance(x.get(m),float) else x.get(m) for m in ("n","mean_net","win_rate","diff_vs_base","p_block")} for p,x in v["all"].items()} for k,v in res.items()}),ensure_ascii=False))
if __name__=="__main__":main()
