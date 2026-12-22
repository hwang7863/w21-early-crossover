"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-22): owner "이런것들은 이미 골든크로스가 지나간도아냐? 내기준은 5호선이 10, 20,
120 이런 거 이렇게 탁 뚫을 때를 얘기하는 건데". The owner's cross = the week the 5-week line goes from below to above the
highest of the longer lines (completed weekly closes, simple averages):
  XA       5w > max(10w, 20w, 120w) this week, and 5w <= that max last week
  XB       same with 10w, 20w, 60w, 120w (the owner's chart lines)
  XA_BO    XA and close above the previous 6-week high on turnover >= 1.5x the prior 10-week average (Minervini breakout part)
  XA_UP    XA and the 40w average higher than 4 weeks ago
Same sample, entry and exits as known_algos (+20% / weekly -10% / 30 sessions, owner price rule). 120 weeks of history are
needed, so signals start about mid-2021 (the first period is short). Pass (연구 기준): mean net > 0 and excess > 0 in both
2020-04..2022-07 and 2022-08..2026-11, 2022-26 week-block p < 0.05/4. 사장님 기준 (owner, 2026-12-22): same with p <= 0.019."""
import json
from datetime import datetime,timezone,date
from pathlib import Path
from . import exploratory_discovery as dsc
from . import exploratory_known_algos as ka

RULES=("XA","XB","XA_BO","XA_UP")
_kwf=ka.week_features
def week_features(b,i):
    f=_kwf(b,i)
    if not f:return f
    c=[x["close"] for x in b];m=lambda k,n:sum(c[k-n+1:k+1])/n
    if i<121 or any((b[k]["week"]-b[k-1]["week"]).days!=7 for k in range(i-120,i+1)):
        f["xa"]=f["xb"]=None;return f
    hiA=lambda k:max(m(k,10),m(k,20),m(k,120));hiB=lambda k:max(m(k,10),m(k,20),m(k,60),m(k,120))
    f["xa"]=m(i,5)>hiA(i) and m(i-1,5)<=hiA(i-1)
    f["xb"]=m(i,5)>hiB(i) and m(i-1,5)<=hiB(i-1)
    return f

def match(name,r):
    if r.get("xa") is None:return False
    if name=="XA":return r["xa"]
    if name=="XB":return r["xb"]
    if name=="XA_BO":return r["xa"] and ka.breakout(r,1.5)
    if name=="XA_UP":return r["xa"] and r["ma40"]>r["ma40_4"]
    raise ValueError(name)

def run(rows):
    from statistics import mean
    eligible=[r for r in rows if r.get("xa") is not None]
    return dict(base=dict(n=len(rows),eligible=len(eligible),mean_net=mean(r["net"] for r in eligible) if eligible else None,
                          hit20_rate=sum(r["net"]>=.19 for r in eligible)/len(eligible) if eligible else None),
                rules={n:ka.stats([r for r in rows if match(n,r)]) for n in RULES})

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=week_features
    res={}
    a=window_loader()();s=flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END);del a
    res["2020-22"]=run(s);del s
    flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2019,1,2),date(2026,11,30),date(2026,11,30)
    b=ev.load();s=flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30");del b
    res["2022-26"]=run(s);del s
    def ok(n,alpha):
        a,b=res["2020-22"]["rules"][n],res["2022-26"]["rules"][n]
        return bool(a.get("n") and b.get("n") and a["mean_net"]>0 and a["mean_excess"]>0 and b["mean_net"]>0 and b["mean_excess"]>0 and b["p_block"]<=alpha)
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",requested_by="owner",results=res,
        passes_research={n:ok(n,.05/len(RULES)-1e-12) for n in RULES},passes_owner={n:ok(n,.019) for n in RULES},
        warning="Weekly simple averages of raw-adjusted closes; first period starts ~2021 because 120 weeks are needed. Not a recommendation.")
    Path("research/status/exploratory_hw_cross.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(report["passes_research"],report["passes_owner"])
if __name__=="__main__":main()
