"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-22): owner "내기준으로 단타를한다면?" / "응 단타 시험해봐".
Daily bars only (no intraday data), so morning/afternoon trading cannot be tested. Same entries as the albatross test:
discovery sample + owner price rule; entry day k = the session after the signal week. 0.5% cost per round trip.
Policies:
  base            buy open k; +20% / weekly close -10% / 30 sessions (house rule; exploratory_albatross.sim)
  day_open_close  buy open k, sell close k
  close_bet_sig   buy the signal day's close (k-1), sell open k   [the signal needs that close: slight look-ahead]
  close_bet_next  buy close k, sell open k+1
  hold1/3/5       buy open k, sell close k+1 / k+3 / k+5
  t5_h5           buy open k; +5% target, -5% stop (intraday, stop-first), else close k+5
  t10_h10         buy open k; +10% target, -5% stop, else close k+10
Cohorts: all; quiet_peak_calm. Periods 2020-04..2022-07 and 2022-08..2026-11.
A policy beats base if its mean net per trade is higher in BOTH periods and the 2022-26 paired difference has week-block
p < 0.05 (all cohort). Net per holding session is reported for information only."""
import json
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_albatross as alb
from .exploratory_breakout import COST

POLICIES=("base","day_open_close","close_bet_sig","close_bet_next","hold1","hold3","hold5","t5_h5","t10_h10")

def consecutive(series,pos,a,b):
    return all(pos.get(series[j]["date"])==pos.get(series[j-1]["date"])+1 for j in range(a+1,b+1))

def net(buy,sell):return sell/buy*(1-COST)-1

def short(series,k,pos,policy):
    o=series[k]["open"]
    def m(n,sessions,why="time"):return dict(status="measured",net=n,sessions=sessions,reason=why)
    if policy=="day_open_close":return m(net(o,series[k]["close"]),1)
    if policy=="close_bet_sig":
        if k<1 or not consecutive(series,pos,k-1,k):return dict(status="unresolved_gap")
        return m(net(series[k-1]["close"],o),1)
    need={"close_bet_next":1,"hold1":1,"hold3":3,"hold5":5,"t5_h5":5,"t10_h10":10}[policy]
    if k+need>=len(series) or not consecutive(series,pos,k,k+need):return dict(status="unresolved_gap")
    if policy=="close_bet_next":return m(net(series[k]["close"],series[k+1]["open"]),1)
    if policy.startswith("hold"):return m(net(o,series[k+need]["close"]),need+1)
    target=.05 if policy=="t5_h5" else .10
    tp=o*(1+target)/(1-COST);sl=o*.95
    for j in range(k,k+need+1):
        x=series[j]
        if j>k and x["open"]<=sl:return m(net(o,x["open"]),j-k+1,"stop_gap")
        if j>k and x["open"]>=tp:return m(net(o,x["open"]),j-k+1,"target_gap")
        if x["low"]<=sl:return m(net(o,sl),j-k+1,"stop")
        if x["high"]>=tp:return m(net(o,tp),j-k+1,"target")
    return m(net(o,series[k+need]["close"]),need+1)

OUT={}
_orig=dsc.simulate
def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=_orig(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured":
        res={p:(alb.sim(s,k,entry,pos,calendar,"base") if p=="base" else short(s,k,pos,p)) for p in POLICIES}
        OUT[s[k]["code"],str(s[k]["date"])]=res if all(r["status"]=="measured" for r in res.values()) else None
    return o

def summarize(rows):
    out={}
    for p in POLICIES:
        v=[r["alt"][p] for r in rows]
        if not v:out[p]=dict(n=0);continue
        nets=[x["net"] for x in v]
        out[p]=dict(n=len(v),mean_net=mean(nets),win_rate=sum(n>0 for n in nets)/len(v),loss_rate=sum(n<0 for n in nets)/len(v),
            avg_win=mean([n for n in nets if n>0] or [0]),avg_loss=mean([n for n in nets if n<0] or [0]),worst=min(nets),
            mean_sessions=mean(x["sessions"] for x in v),net_per_session=mean(nets)/mean(x["sessions"] for x in v))
        if p!="base":
            d=[(r["week"],r["alt"][p]["net"]-r["alt"]["base"]["net"]) for r in rows]
            out[p]["diff_vs_base"]=mean(x for _,x in d);out[p]["p_block"]=alb.block_p(d)
    return out

def attach(sample):
    rows=[]
    for r in sample:
        a=OUT.get((r["code"],r["entry"]))
        if a:rows.append(dict(week=r["week"],qp=r["weeks_since_peak"]>=alb.QP_WEEKS and r["volatility"]<=alb.QP_VOL,alt=a))
    return rows

def judge(res):
    a,b=res["2020-22"]["all"],res["2022-26"]["all"]
    return {p:bool(a[p]["mean_net"]>a["base"]["mean_net"] and b[p]["mean_net"]>b["base"]["mean_net"] and b[p]["p_block"]<.05) for p in POLICIES[1:]}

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
        note="Daily bars only; intraday (morning/afternoon) trading is not testable with this data.",
        price_rule=dict(min_price=flt.MIN_PRICE,min_cap_won=flt.MIN_CAP),results=res,beats_base=judge(res),
        warning="Same entries for all policies. close_bet_sig has slight look-ahead. 2022-26 seen in earlier studies. Not a recommendation.")
    Path("research/status/exploratory_daytrade.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(report["beats_base"]))
if __name__=="__main__":main()
