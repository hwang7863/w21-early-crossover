"""Owner's question (2026-12-13): with one stock held for up to a month, new good signals appear meanwhile. Should the
held stock be sold to switch to the new one?

Events: exploratory_pullback uptrend_rebreak signals, existing exit (+20% / 30 sessions / weekly stop), cost 0.5% round trip.
1. Pairs: for every held trade A and every new signal B of the same cohort whose entry session falls strictly inside A's
   holding (after A's entry, before A's exit session), compare keeping A with selling A at B's entry open and buying B.
   keep = 1 + A's net; switch = (A's open that day / A's entry) x (1 - cost) x (1 + B's net). Grouped by A's state at that
   open (unrealised gain, sessions held). Pairs overlap, so they are not independent.
2. One position at a time with all capital (as breakout.sequential), with switching rules fixed before results.
Exploratory; uses only information known at B's entry open to decide."""
import json
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean
from .exploratory_breakout import COST
from .exploratory_pullback import build_events

RULES={
    "never":lambda s:False,
    "always":lambda s:True,
    "losing":lambda s:s["unreal"]<0,
    "stagnant":lambda s:s["unreal"]<.05 and s["held"]>=10,
    "losing_or_stagnant":lambda s:s["unreal"]<0 or (s["unreal"]<.05 and s["held"]>=10),
    "to_better_earnings":lambda s:s["new"]["earnings"]=="improving" and s["cur"]["earnings"]!="improving"}

def prepare(events,by,pos,policy):
    out=[]
    for e in events:
        o=e["outcomes"][policy]
        if o.get("status")!="measured":continue
        s=by[e["code"]];d=date.fromisoformat(e["entry_date"])
        k=next(i for i,x in enumerate(s) if x["date"]==d);i=pos[d]
        out.append(dict(code=e["code"],entry_date=e["entry_date"],surge=e["surge"],earnings=e["earnings"],name=e.get("name"),
            i=i,exit_i=i+o["sessions"],net=o["net"],entry=s[k]["open"],opens=[x["open"] for x in s[k:k+o["sessions"]+1]]))
    return sorted(out,key=lambda t:(t["entry_date"],-t["surge"]))

def value_at(t,i):
    """Held trade t's open on calendar index i (entry..exit is contiguous) relative to its entry."""
    return t["opens"][i-t["i"]]/t["entry"]

def pairs(trades):
    rows=[]
    for a in trades:
        for b in trades:
            if b["code"]==a["code"] or not a["i"]<b["i"]<a["exit_i"]:continue
            v=value_at(a,b["i"])
            rows.append(dict(unreal=v-1,held=b["i"]-a["i"],diff=v*(1-COST)*(1+b["net"])-(1+a["net"])))
    return rows

def pair_summary(rows):
    buckets=(("below_-5%",lambda r:r["unreal"]<-.05),("-5%_to_0",lambda r:-.05<=r["unreal"]<0),
        ("0_to_+10%",lambda r:0<=r["unreal"]<.10),("+10%_or_more",lambda r:r["unreal"]>=.10),
        ("held_under_10",lambda r:r["held"]<10),("held_10_or_more",lambda r:r["held"]>=10))
    def s(rs):return dict(n=len(rs),mean_diff=mean(r["diff"] for r in rs),switch_better=mean(r["diff"]>0 for r in rs)) if rs else dict(n=0)
    return dict(all=s(rows),**{n:s([r for r in rows if f(r)]) for n,f in buckets})

def sequential_switch(trades,rule):
    equity=peak=1.0;mdd=0;cur=None;n=switches=0;years={}
    def close(mult,year):
        nonlocal equity,peak,mdd
        equity*=mult;peak=max(peak,equity);mdd=max(mdd,1-equity/peak)
        y=years.setdefault(year,1.0);years[year]=y*mult
    for t in trades:
        if cur and t["i"]>cur["exit_i"]:
            close(1+cur["net"],cur["entry_date"][:4]);cur=None
        if cur is None:
            cur=t;n+=1;continue
        if t["code"]==cur["code"] or t["i"]>=cur["exit_i"] or t["i"]<=cur["i"]:continue
        v=value_at(cur,t["i"])
        if rule(dict(unreal=v-1,held=t["i"]-cur["i"],new=t,cur=cur)):
            close(v*(1-COST),cur["entry_date"][:4]);cur=t;n+=1;switches+=1
    if cur:close(1+cur["net"],cur["entry_date"][:4])
    return dict(trades=n,switches=switches,final_multiple=equity,max_drawdown=mdd,years=years)

COHORTS=(("uptrend_rebreak",lambda e:True),("earnings_improving",lambda e:e["earnings"]=="improving"),
    ("leader_attention",lambda e:e["kind"]=="leader" and e["attention"]),
    ("leader_attention_earnings_improving",lambda e:e["kind"]=="leader" and e["attention"] and e["earnings"]=="improving"))

def main():
    events,calendar,pos,by=build_events()
    events=[e for e in events if e["pattern"]=="uptrend_rebreak"]
    out={}
    for cname,keep in COHORTS:
        for policy in ("t20_w7","t20_w10"):
            tr=prepare([e for e in events if keep(e)],by,pos,policy)
            out[f"{cname}|{policy}"]=dict(signals=len(tr),pairs=pair_summary(pairs(tr)),
                sequential={r:sequential_switch(tr,f) for r,f in RULES.items()})
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_only",requested_by="owner",cost=COST,
        rules=list(RULES),groups=out,
        warning="Switching rules fixed before results; pairs overlap; same exits as the existing rule. Exploratory only.")
    Path("research/status/exploratory_switch_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps({k:{r:round(v["sequential"][r]["final_multiple"],2) for r in RULES} for k,v in out.items()},ensure_ascii=False))
if __name__=="__main__":main()
