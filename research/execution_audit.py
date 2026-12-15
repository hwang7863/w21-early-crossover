"""Execution realism audit (2026-12-15, reviewer gap): backtests buy at the next session's open. When that open is far
above the previous close (near the +30% daily limit) a real order often cannot fill, and a gap that large changes the
trade. For the owner's base pattern (uptrend_rebreak, fair-test universe) in both windows: share of entries by opening
gap, and mean net (weekly -10%) with and without large-gap entries."""
import json
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean
from .exploratory_fair import common_share,features,LIQ

BANDS=[(-1,.05,"under 5%"),(.05,.10,"5-10%"),(.10,.20,"10-20%"),(.20,.29,"20-29%"),(.29,9,"29%+ (limit-up)")]

def gap_of(s,k):
    return s[k]["open"]/s[k-1]["close"]-1 if k>0 and s[k-1]["close"] else None

def audit(ev,by,keep):
    dix={c:{x["date"]:k for k,x in enumerate(s)} for c,s in by.items()}
    rows=[]
    for e in ev:
        if e["pattern"]!="uptrend_rebreak" or not keep(e):continue
        o=e["outcomes"]["t20_w10"]
        if o["status"]!="measured":continue
        s=by[e["code"]];k=dix[e["code"]].get(date.fromisoformat(e["entry_date"]))
        f=features(s,k) if k is not None else None
        if not common_share(e["code"],e.get("name")) or not f or f["turn"]<LIQ:continue
        g=gap_of(s,k)
        if g is not None:rows.append((g,o["net"]))
    out=dict(n=len(rows),mean_all=mean(n for _,n in rows) if rows else None,bands={})
    for lo,hi,name in BANDS:
        v=[n for g,n in rows if lo<=g<hi]
        out["bands"][name]=dict(n=len(v),share=len(v)/len(rows) if rows else None,mean_net=mean(v) if v else None)
    for cut in (.10,.20):
        v=[n for g,n in rows if g<cut]
        out[f"mean_without_gap_over_{int(cut*100)}pct"]=mean(v) if v else None
    return out

def main():
    from . import exploratory_pullback as pb
    from .unseen_test import window_loader,PRICE_END,SIGNAL_END
    res={}
    ev,cal,pos,by=pb.build_events()
    res["2022-08..2026-11"]=audit(ev,by,lambda e:e["week"]>SIGNAL_END);del ev,by
    pb.load=window_loader();pb.END=PRICE_END
    ev,cal,pos,by=pb.build_events()
    res["2020-04..2022-07"]=audit(ev,by,lambda e:e["week"]<=SIGNAL_END);del ev,by
    Path("research/status/execution_audit_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        windows=res,warning="Opening gap vs previous close on adjusted prices. Diagnostic only."),ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(res,default=str))
if __name__=="__main__":main()
