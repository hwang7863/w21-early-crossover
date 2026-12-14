"""PRE-REGISTERED entry scaling comparison (VALIDATION_PROTOCOL 2026-12-14): all at once vs pyramiding (+5% add) vs
averaging down (-5% add). Exit unchanged and measured from the first entry; the whole position leaves together."""
import json
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean
from .exploratory_breakout import COST,sequential

ADD=.05
VARIANTS=("full","pyramid","average")

def scaled(series,k,o,variant):
    """o: simulate() outcome for an entry at series[k]['open']. Returns net on total capital."""
    if variant=="full":return o["net"]
    entry=series[k]["open"];exit_price=entry*(1+o["net"])/(1-COST);j_exit=k+o["sessions"]
    first=.5*(exit_price/entry*(1-COST)-1)
    fill=None
    for j in range(k,j_exit):
        x=series[j];op=x["open"] if j>k else entry
        if variant=="pyramid" and x["high"]>=entry*(1+ADD):fill=max(op,entry*(1+ADD));break
        if variant=="average" and x["low"]<=entry*(1-ADD):fill=min(op,entry*(1-ADD));break
    second=.5*(exit_price/fill*(1-COST)-1) if fill else 0.0
    return first+second

def stats(nets):
    return dict(n=len(nets),mean=mean(nets),profit_share=mean(x>0 for x in nets),worst=min(nets)) if nets else dict(n=0)

def run_window(name,events,calendar,by,keep):
    out={}
    for pol in ("t20_w10","t20_w7"):
        rows=[]
        for e in events:
            if e["pattern"]!="uptrend_rebreak" or not keep(e):continue
            o=e["outcomes"][pol]
            if o["status"]!="measured":continue
            s=by[e["code"]];k={x["date"]:i for i,x in enumerate(s)}[date.fromisoformat(e["entry_date"])]
            rows.append((e,{v:scaled(s,k,o,v) for v in VARIANTS}))
        res={}
        for v in VARIANTS:
            nets=[r[v] for _,r in rows]
            seq=sequential([dict(e,outcomes={"p":dict(e["outcomes"][pol],net=r[v])}) for e,r in rows],calendar,"p")
            years={}
            for e,r in rows:years.setdefault(e["entry_date"][:4],[]).append(r[v])
            res[v]=dict(stats(nets),compounded=seq["final_multiple"],max_drawdown=seq["max_drawdown"],
                by_year={y:stats(n) for y,n in sorted(years.items())})
        out[pol]=res
    return out

def main():
    from . import exploratory_pullback as pb
    from .unseen_test import window_loader,PRICE_END,SIGNAL_END
    res={}
    ev,cal,pos,by=pb.build_events()
    res["2022-08..2026-11"]=run_window("B",ev,cal,by,lambda e:e["week"]>SIGNAL_END);del ev,by
    pb.load=window_loader();pb.END=PRICE_END
    ev,cal,pos,by=pb.build_events()
    res["2020-04..2022-07"]=run_window("A",ev,cal,by,lambda e:e["week"]<=SIGNAL_END);del ev,by
    verdict={}
    for pol in ("t20_w10","t20_w7"):
        for v in ("pyramid","average"):
            per=[res[w][pol] for w in res]
            tot=lambda var:sum(p[var]["mean"]*p[var]["n"] for p in per)/sum(p[var]["n"] for p in per)
            comp=lambda var:__import__("math").prod(p[var]["compounded"] for p in per)
            verdict[f"{pol}|{v}"]=dict(mean=tot(v),full_mean=tot("full"),compounded=comp(v),full_compounded=comp("full"),
                both_windows=all(p[v]["mean"]>p["full"]["mean"] for p in per))
            d=verdict[f"{pol}|{v}"];d["better"]=d["mean"]>d["full_mean"] and d["compounded"]>d["full_compounded"] and d["both_windows"]
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_in_sample",add_trigger=ADD,
        windows=res,verdict=verdict,warning="In-sample; adds filled at the trigger price (or the open on a gap). Not a recommendation.")
    Path("research/status/exploratory_scaling_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(verdict,default=str))
if __name__=="__main__":main()
