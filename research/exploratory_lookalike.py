"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-18): find weekly shapes like 한국피아이엠 from 2025-09-05 (bottom) to
2026-12-04 (the week after its 11/24 breakout), the owner's "한국피아이엠처럼 12월 4주 정도 되는 모양".
Template: research/templates/kpi_20261204.json (66 weekly closes and turnovers). For every stock-week with 66 contiguous
completed weeks ending there: similarity = mean of (a) correlation of log closes and (b) correlation of log(1+turnover)
with the template. Sample and outcomes = exploratory_discovery.sample (liquid common shares, entry next open, +20% /
weekly -10% / 30 sessions, excess vs all samples entering that day). 한국피아이엠 itself is excluded.
Judged: similarity >= 0.80. Passes if in BOTH windows (2020-04..2022-07, 2022-08..2026-11) n >= 30, mean net > 0,
mean excess > 0, week-block p < 0.05. Similarity deciles are reported. Also lists the closest shapes in the latest week
(unproven watch list)."""
import json,math
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
import numpy as np
from . import exploratory_discovery as dsc
from .weekly import weekly

TEMPLATE=Path("research/templates/kpi_20261204.json");CUT=.80

def zrow(a):
    a=a-a.mean(axis=-1,keepdims=True);s=np.sqrt((a*a).sum(axis=-1,keepdims=True));return np.where(s>0,a/np.where(s>0,s,1),0)

def similarity_table(bars,tpl):
    L=len(tpl["close"]);tp=zrow(np.log(np.array(tpl["close"],float)));tv=zrow(np.log1p(np.array(tpl["turnover"],float)))
    out={}
    for code,b in bars.items():
        if len(b)<L:continue
        wk=[x["week"] for x in b];c=np.log(np.array([x["close"] for x in b],float));v=np.log1p(np.array([x["turnover"] for x in b],float)/1e9)
        gap=np.array([0]+[(wk[k]-wk[k-1]).days!=7 for k in range(1,len(b))],int);cg=np.cumsum(gap)
        P=np.lib.stride_tricks.sliding_window_view(c,L);V=np.lib.stride_tricks.sliding_window_view(v,L)
        sim=((zrow(P)*tp).sum(1)+(zrow(V)*tv).sum(1))/2
        for j,s in enumerate(sim):
            i=j+L-1
            if cg[i]-cg[j]==0:out[(code,str(wk[i]))]=float(s)
    return out

def stats(rows):
    from statistics import mean
    if not rows:return dict(n=0)
    p,weeks=dsc.block_p(rows)
    yrs=defaultdict(list)
    for r in rows:yrs[r["entry"][:4]].append(r)
    return dict(n=len(rows),weeks=weeks,mean_net=mean(r["net"] for r in rows),mean_excess=mean(r["excess"] for r in rows),
        hit_rate=sum(r["net"]>0 for r in rows)/len(rows),p_block=p,
        by_year={y:dict(n=len(v),mean_net=mean(r["net"] for r in v)) for y,v in sorted(yrs.items())})

def window(rows,calendar,names,first,last,tpl):
    bars=weekly(rows,calendar,max(calendar))
    sims=similarity_table(bars,tpl)
    sample=[r for r in dsc.sample(rows,calendar,names,first,last) if r["code"]!=tpl["code"]]
    for r in sample:r["sim"]=sims.get((r["code"],r["week"]))
    sample=[r for r in sample if r["sim"] is not None]
    v=sorted(r["sim"] for r in sample);cuts=[v[int(len(v)*q/10)] for q in range(1,10)]
    from bisect import bisect_right
    dec=defaultdict(list)
    for r in sample:dec[bisect_right(cuts,r["sim"])].append(r)
    judged=[r for r in sample if r["sim"]>=CUT]
    res=dict(all=stats(sample),judged=stats(judged),decile_cuts=cuts,deciles={str(k):{x:stats(dec[k]).get(x) for x in ("n","mean_net","mean_excess","hit_rate")} for k in sorted(dec)},
        top_examples=[dict(name=r["name"],week=r["week"],sim=round(r["sim"],3),net=r["net"]) for r in sorted(judged,key=lambda r:-r["sim"])[:12]])
    return res

def latest_scan(rows,calendar,names,tpl):
    """Closest shapes in the latest completed week (raw prices: adjustment factors end 2026-11-30)."""
    bars=weekly(rows,calendar,max(calendar));sims=similarity_table(bars,tpl);res={}
    if True:
        lw=max(w for _,w in sims);liq={}
        by=defaultdict(list)
        for x in rows:by[x["code"]].append(x)
        for code,s in by.items():
            s.sort(key=lambda x:x["date"]);liq[code]=sum(x["turnover"] for x in s[-20:])/20
        cand=sorted(((s,c) for (c,w),s in sims.items() if w==lw and c!=tpl["code"] and c.split(":")[1].endswith("0")),reverse=True)[:15]
        res["latest_week"]=lw
        res["latest_closest"]=[dict(code=c,name=names.get(c),sim=round(s,3),turnover20_eok=round(liq.get(c,0)/1e8,1)) for s,c in cand]
    return res

def main():
    from .unseen_test import window_loader,SIGNAL_END
    from . import exploratory_events as ev
    tpl=json.loads(TEMPLATE.read_text())
    ev.START,ev.END,ev.LAST=date(2024,6,1),date.today(),date.today()
    b=ev.load(adjusted=False);latest=latest_scan(b[0],b[1],b[2],tpl);del b
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();res={"2022-08..2026-11":window(b[0],b[1],b[2],"2022-08-01","2026-11-30",tpl)};del b
    a=window_loader()();res["2020-04..2022-07"]=window(a[0],a[1],a[2],"2020-04-01",SIGNAL_END,tpl);del a
    ok=lambda s:bool(s.get("n",0)>=30 and s["mean_net"]>0 and s["mean_excess"]>0 and s["p_block"]<.05)
    passes=all(ok(w["judged"]) for w in res.values())
    Path("research/status/exploratory_lookalike_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered",template=str(TEMPLATE),cut=CUT,passes=passes,windows=res,latest=latest,
        warning="One template from one 2026 winner; the 2022-08..2026-11 window contains it (the stock itself is excluded). Not a recommendation."),
        ensure_ascii=False,default=str,indent=1)+"\n")
    print(passes,json.dumps({w:dict(all={k:v["all"].get(k) for k in ("n","mean_net")},judged={k:v["judged"].get(k) for k in ("n","mean_net","mean_excess","p_block")},deciles=v["deciles"]) for w,v in res.items()},default=str)[:3500])
    print(json.dumps(latest,ensure_ascii=False))
if __name__=="__main__":main()
