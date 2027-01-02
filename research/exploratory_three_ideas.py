"""PRE-REGISTERED (VALIDATION_PROTOCOL 2027-01-02 three ideas). Owner: "다른 새로운 이론도 만들어서 시험해봐". Three researcher's theories, none tested
before; the owner's hypothesis is unchanged. All inputs are known at the signal week's close (sessions before the entry day only).
  REACT "실적 발표 반응": a quarterly report was filed in the 14 days up to the signal week's end (and usable by available_on), its operating profit is
    positive and 30%+ above the same quarter a year before (or that one was a loss), AND the market answered: signal close >= 5% above the last close before
    the filing day, and average turnover since the filing day >= 1.5x the 20 sessions before it. (Why: the market digests good results slowly.)
  ACCUM "조용히 모으기": in the last 60 sessions >= 60% of the turnover of rising and falling days traded on rising days, while the price moved only
    between -5% and +10% over those sessions. (Why: someone is buying without lifting the price yet.)
  SHRINK "주식 수가 주는 회사": listed shares are 0.5% to 15% fewer than 125 sessions earlier (cancelled treasury shares; larger drops are mergers or
    capital reductions). (Why: the same profit is shared by fewer shares, and the company itself is buying.)
JUDGED (6): each alone (parent ALL) and each with the owner's golden cross week, _G (parent G). No threshold was tuned.
PASS: mean net > 0 and mean excess > 0 in BOTH 2020-04..2022-07 and 2022-08..2026-11, 2022-26 excess above the parent's, n >= 100 in each window, and
2022-26 8-week-block p < .05/6 (research) or <= .019 (owner). Sample, entry, exits, cost and owner price rule as exploratory_next_rule.
USABLE for an owner who buys one stock: PASS and, in both windows, at most 25% of random-choice one-stock histories end below the start with a median
above 1. Limits: preliminary results are sometimes published before the filing, so REACT can be late; periods were seen before; six tries here on
top of many earlier ones make a lucky pass more likely. A pass only earns a forward-log rule."""
import json,os
from collections import defaultdict
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_known_algos as ka
from . import exploratory_next_rule as nr
from . import exploratory_one_stock as one
from . import exploratory_pick_one as po
from .weekly import week_end

IDEAS=("REACT","ACCUM","SHRINK");JUDGED={**{x:"ALL" for x in IDEAS},**{x+"_G":"G" for x in IDEAS}};GROUPS=("ALL","G")+tuple(JUDGED);MIN_N=100
TAGS={};SHARES={};LOOK=None

def build_gate(rows):
    """Price-rule gate, and the listed shares saved before unseen_test.window_loader drops that field (fix 2027-01-02)."""
    from . import exploratory_filtered as flt
    for x in rows:
        k=(x["code"],str(x["date"]))
        if x.get("listed_shares"):SHARES[k]=float(x["listed_shares"])
        if flt.ok(x):flt.GATE.add(k)

def report_lookup(records):
    """look(code, week) -> filing day of a good quarter filed in the 14 days up to week, or None. First filed version only."""
    first={}
    for x in records:
        if x.get("operating_profit") is None or x.get("currency")!="KRW":continue
        k=(x["code"],x["scope"],x["year"]*4+x["quarter"]-1);v=(x["available_on"],x["receipt"])
        if k not in first or v<(first[k]["available_on"],first[k]["receipt"]):first[k]=x
    by=defaultdict(dict)
    for (c,s,k),x in first.items():by[c,s][k]=x
    def look(code,week):
        asof=week.replace("-","");lo=str(date.fromisoformat(week)-timedelta(days=13)).replace("-","")
        for scope in("CFS","OFS"):
            q=by.get((code,scope));known=[k for k,x in q.items() if x["available_on"]<=asof] if q else []
            if not known:continue
            k=max(known);x=q[k];y=q.get(k-4)
            if not lo<=x["receipt"][:8]<=asof or not y or y["available_on"]>asof:return None
            op,base=float(x["operating_profit"]),float(y["operating_profit"])
            if op>0 and(base<=0 or op>=1.3*base):d=x["receipt"][:8];return date(int(d[:4]),int(d[4:6]),int(d[6:]))
            return None
        return None
    return look

def react(s,k,filed):
    """(price answer, turnover multiple) from the sessions before index k, or None."""
    if not filed:return None
    a=next((j for j in range(k-1,max(-1,k-20),-1) if s[j]["date"]<filed),None)
    if a is None or a<20 or a>=k-1:return None
    b=mean(x["turnover"] for x in s[a-19:a+1]);return (s[k-1]["close"]/s[a]["close"]-1,mean(x["turnover"] for x in s[a+1:k])/b) if b>0 else None

def accum(s,k):
    """(share of turnover on rising days, price change) over the last 60 sessions before k."""
    if k<61:return None
    up=dn=0.
    for j in range(k-60,k):
        d=s[j]["close"]-s[j-1]["close"]
        if d>0:up+=s[j]["turnover"]
        elif d<0:dn+=s[j]["turnover"]
    return (up/(up+dn),s[k-1]["close"]/s[k-61]["close"]-1) if up+dn else None

def shrink(s,k):
    if k<126:return None
    a,b=(SHARES.get((s[j]["code"],str(s[j]["date"]))) for j in(k-126,k-1));return b/a if a and b else None

def tags(s,k,look):
    """{idea: strength} for the ideas that hold just before session k."""
    out={};week=str(week_end(s[k-1]["date"]));code=s[k]["code"].split(":")[-1]
    r=react(s,k,look(code,week))
    if r and r[0]>=.05 and r[1]>=1.5:out["REACT"]=r[0]
    a=accum(s,k)
    if a and a[0]>=.60 and -.05<=a[1]<=.10:out["ACCUM"]=a[0]
    h=shrink(s,k)
    if h and .85<=h<=.995:out["SHRINK"]=1-h
    return out

def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=po.simulate(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured":TAGS[(s[k]["code"],str(s[k]["date"]))]=tags(s,k,LOOK)
    return o

def match(n,r):
    if n in("ALL","G"):return nr.match(n,r)
    return n.split("_")[0] in r["tags"] and (not n.endswith("_G") or r["golden"])

def evaluate(rs,years):
    res={}
    for n in GROUPS:
        sel=[r for r in rs if match(n,r)];x=nr.stats(sel)
        if n in JUDGED and len(sel)>=20:
            x["random_account"]={k:v for k,v in one.summarize([(r["entry"],po.ALT[(r["code"],r["entry"])]) for r in sel],years).items() if k in("p5","median","p95","below_start","below_half","double")}
            x["recent"]=[dict(name=r["name"],week=r["week"],net=r["net"]) for r in sorted(sel,key=lambda r:r["week"])[-8:]]
        res[n]=x
    return res

def verdict(a,b):
    out={}
    for n,parent in JUDGED.items():
        x,y=a[n],b[n]
        if min(x["n"],y["n"])<MIN_N:out[n]=dict(research=False,owner=False,usable=False,why="too few",n=[x["n"],y["n"]]);continue
        ok=all(w["mean_net"]>0 and w["mean_excess"]>0 for w in(x,y));beats=y["mean_excess"]>b[parent]["mean_excess"];p=y["p_block8"];owner=ok and beats and p<=.019
        out[n]=dict(signs_ok=ok,beats_parent=beats,p=p,research=ok and beats and p<.05/len(JUDGED),owner=owner,
            usable=owner and all(w["random_account"]["median"]>1 and w["random_account"]["below_start"]<=.25 for w in(x,y)))
    return out

def save(per,rs):
    ka.add_rs(rs)
    for r in rs:r["tags"]=TAGS[(r["code"],r["entry"])]
    e=sorted(r["entry"] for r in rs);res=evaluate(rs,(date.fromisoformat(e[-1])-date.fromisoformat(e[0])).days/365.25)
    Path(f"research/status/exploratory_three_ideas_{per}.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",
        requested_by="owner",period=per,results=res,warning="Exposed periods; six judged tries. Not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    print(per,json.dumps(res,ensure_ascii=False))

def main():
    global LOOK
    from . import dart_multi
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    LOOK=report_lookup(dart_multi.build(dart_multi.load())[0])
    flt.build_gate=build_gate
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=nr.week_features;dsc.simulate=simulate
    if os.environ.get("PERIOD")!="2":
        a=window_loader()();save("2020-22",flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END));del a
    if os.environ.get("PERIOD")!="1":
        flt.GATE.clear();TAGS.clear();SHARES.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
        b=ev.load();save("2022-26",flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30"))
if __name__=="__main__":main()
