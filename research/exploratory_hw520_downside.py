"""DESCRIPTIVE (owner 2026-12-22 "응 HW520 떨어질때 얼마나 떨어지는지 재봐"; no pass/fail): how far trades fall, by entry rule.
Same sample, entry (next open) and exits as known_algos / owner_mix (+20% / weekly close -10% sold next open / 30 sessions,
cost 0.5%, owner price rule). Per trade: net result, exit reason, deepest low while held (vs entry), and for weekly-stop
exits whether the price later reached +20% of entry within the 30 sessions (the stop sold a stock that came back).
Groups: all; W21 (5w crossed above 20w within 4 weeks: the early-turn piece); XA_BO (5w through max(10w,20w,120w) this
week + 6-week-high breakout); TT_BO (Minervini breakout); HW520 (TT_BO + W21)."""
import json
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean,median
from . import exploratory_discovery as dsc
from . import exploratory_known_algos as ka
from . import exploratory_owner_mix as om
from .exploratory_breakout import HOLD
from .exploratory_hw_cross import week_features as cross_wf

PATH={}
def week_features(b,i):
    f=om.week_features(b,i)
    if f:
        x=cross_wf(b,i);f["xa"]=x.get("xa") if x else None
    return f

def path_stats(s,k,entry,o):
    """Deepest low while held and, for a weekly stop, the best high left in the 30-session window."""
    end=k+o["sessions"];low=min(x["low"] for x in s[k:end+1])
    after=max((x["high"] for x in s[end:k+HOLD+1]),default=None) if o["reason"]=="weekly_stop" else None
    return dict(mae=low/entry-1,reason=o["reason"],came_back20=None if after is None else after>=entry*1.2)

_orig=dsc.simulate
def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=_orig(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured":PATH[s[k]["code"],str(s[k]["date"])]=path_stats(s,k,entry,o)
    return o

GROUPS={"all":lambda r:True,"W21":lambda r:r["w21"],"XA_BO":lambda r:bool(r.get("xa")) and ka.breakout(r,1.5),
        "TT_BO":lambda r:om.tt_bo(r),"HW520":lambda r:om.tt_bo(r) and r["w21"]}

def q(v,p):
    v=sorted(v);return v[min(len(v)-1,int(p*len(v)))] if v else None

def describe(rows):
    if not rows:return dict(n=0)
    net=[r["net"] for r in rows];mae=[r["mae"] for r in rows];stops=[r for r in rows if r["reason"]=="weekly_stop"]
    losers=[x for x in net if x<0]
    return dict(n=len(rows),mean_net=mean(net),hit20=sum(x>=.19 for x in net)/len(rows),
        loss_rate=len(losers)/len(rows),mean_loss=mean(losers) if losers else None,
        stop_rate=len(stops)/len(rows),mean_stop_net=mean(r["net"] for r in stops) if stops else None,
        stop_came_back20=sum(bool(r["came_back20"]) for r in stops)/len(stops) if stops else None,
        net_p10=q(net,.10),net_p5=q(net,.05),net_p1=q(net,.01),worst=min(net),
        share_net_le_minus15=sum(x<=-.15 for x in net)/len(rows),share_net_le_minus25=sum(x<=-.25 for x in net)/len(rows),
        mae_median=median(mae),mae_p10=q(mae,.10),share_mae_le_minus20=sum(x<=-.20 for x in mae)/len(rows),
        worst5=[dict(name=r.get("name"),entry=r["entry"],net=round(r["net"],3),mae=round(r["mae"],3)) for r in sorted(rows,key=lambda r:r["net"])[:5]])

def run(rows):
    ka.add_rs(rows)
    for r in rows:r.update(PATH.get((r["code"],r["entry"]),{}))
    rows=[r for r in rows if "mae" in r]
    return {g:describe([r for r in rows if f(r)]) for g,f in GROUPS.items()}

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=week_features;dsc.simulate=simulate
    res={}
    a=window_loader()();s=flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END);del a
    res["2020-22"]=run(s);del s;PATH.clear()
    flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2019,1,2),date(2026,11,30),date(2026,11,30)
    b=ev.load();s=flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30");del b
    res["2022-26"]=run(s);del s
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="descriptive",requested_by="owner",results=res,
        warning="Descriptive only, no pass/fail. Weekly stop sells at the next open, so losses can exceed -10%. Not a recommendation.")
    Path("research/status/exploratory_hw520_downside.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print({p:{g:(v["n"],round(v.get("mean_net") or 0,4)) for g,v in x.items()} for p,x in res.items()})
if __name__=="__main__":main()
