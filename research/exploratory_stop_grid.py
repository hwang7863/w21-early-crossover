"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-22): owner "그럼 -몇프로 손절을 기준으로해야 20%이상먹을확률이 몇이야".
Descriptive grid on the same entries as the albatross/day-trade tests (discovery sample + owner price rule):
+20% target, 30 sessions, 0.5% cost, stop-first on ambiguous bars. Stops:
  daily_X   intraday low touches -X% from the buy price -> sell at that level (or the open if it gaps below)
  weekly_X  weekly close <= -X% -> sell next open (house rule is weekly_10)
  none      no stop
X in 3,5,7,10,15,20. Reported per stop: P(+20% reached), P(stopped), win/loss rates, mean net.
Selection: the stop with the best 2020-04..2022-07 mean net (all cohort) is frozen and reported on 2022-08..2026-11;
it 'beats the house rule' only if its 2022-26 mean net is higher than weekly_10 with paired week-block p < 0.05."""
import json
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_albatross as alb
from .exploratory_breakout import HOLD,COST
from .weekly import week_end

LEVELS=(3,5,7,10,15,20)
POLICIES=tuple(f"daily_{x}" for x in LEVELS)+tuple(f"weekly_{x}" for x in LEVELS)+("none",)
BASE="weekly_10"

def sim(series,k,entry,pos,calendar,policy,target=.20):
    kind,_,lv=policy.partition("_");lv=int(lv)/100 if lv else None
    tp=entry*(1+target)/(1-COST);sl=entry*(1-lv) if lv else None;pending=False
    def done(j,price,why):return dict(status="measured",net=price/entry*(1-COST)-1,sessions=j-k,reason=why)
    for j in range(k,min(k+1+HOLD,len(series))):
        x=series[j]
        if j>k and pos.get(x["date"])!=pos.get(series[j-1]["date"])+1:return dict(status="unresolved_gap")
        o,h,l,c=x["open"],x["high"],x["low"],x["close"]
        if j>k:
            if pending:return done(j,o,"target_gap" if o>=tp else "stop")
            if kind=="daily" and o<=sl:return done(j,o,"stop")
            if o>=tp:return done(j,o,"target_gap")
        if kind=="daily" and l<=sl:return done(j,sl,"stop")
        if h>=tp:return done(j,tp,"target")
        if j==k+HOLD:return done(j,c,"time")
        if kind=="weekly":
            i=pos[x["date"]];nxt=calendar[i+1] if i+1<len(calendar) else None
            if (nxt is None or week_end(nxt)!=week_end(x["date"])) and c<=sl:pending=True
    return dict(status="incomplete_horizon")

OUT={}
_orig=dsc.simulate
def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=_orig(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured":
        res={p:sim(s,k,entry,pos,calendar,p) for p in POLICIES}
        OUT[s[k]["code"],str(s[k]["date"])]=res if all(r["status"]=="measured" for r in res.values()) else None
    return o

def summarize(rows):
    out={}
    for p in POLICIES:
        v=[r["alt"][p] for r in rows]
        if not v:out[p]=dict(n=0);continue
        nets=[x["net"] for x in v]
        out[p]=dict(n=len(v),target_rate=sum("target" in x["reason"] for x in v)/len(v),stop_rate=sum(x["reason"]=="stop" for x in v)/len(v),
            win_rate=sum(n>0 for n in nets)/len(v),loss_rate=sum(n<0 for n in nets)/len(v),mean_net=mean(nets),
            avg_loss=mean([n for n in nets if n<0] or [0]),worst=min(nets),mean_sessions=mean(x["sessions"] for x in v))
        if p!=BASE:
            d=[(r["week"],r["alt"][p]["net"]-r["alt"][BASE]["net"]) for r in rows]
            out[p]["diff_vs_house"]=mean(x for _,x in d);out[p]["p_block"]=alb.block_p(d)
    return out

def attach(sample):
    rows=[]
    for r in sample:
        a=OUT.get((r["code"],r["entry"]))
        if a:rows.append(dict(week=r["week"],qp=r["weeks_since_peak"]>=alb.QP_WEEKS and r["volatility"]<=alb.QP_VOL,alt=a))
    return rows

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
    chosen=max(POLICIES,key=lambda p:res["2020-22"]["all"][p]["mean_net"])
    h=res["2022-26"]["all"][chosen]
    beats=bool(chosen!=BASE and h["mean_net"]>res["2022-26"]["all"][BASE]["mean_net"] and h["p_block"]<.05)
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",requested_by="owner",
        price_rule=dict(min_price=flt.MIN_PRICE,min_cap_won=flt.MIN_CAP),results=res,chosen_on_2020_22=chosen,beats_house_rule=beats,
        warning="Same entries for all stops. 2022-26 seen in earlier studies. Not a recommendation.")
    Path("research/status/exploratory_stop_grid.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(chosen,beats)
if __name__=="__main__":main()
