"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-20): owner "새로운 조합을 보여줘". Mix the one machine rule that held in both
windows (calm trend, frozen 2026-12-15 cuts) with the owner's parts. Same sample/exits as exploratory_combined.
  C  calm trend (60-session volatility <= LOWVOL_CUT and 20w slope >= SLOPE_CUT)
  E  earnings improving by that Friday (operating profit up YoY or turned positive; exploratory_owner_earn.earn_of)
  G  golden cross week (exploratory_gc_combo.golden)
  V  volume week in i-3..i (exploratory_gc_combo.volume)
Judged: C+E only (earnings was the only owner part that raised excess in both windows of the golden-cross combo test).
Passes if in BOTH windows n >= 30, mean net > 0, mean excess > 0, week-block p < 0.05, AND mean excess above C alone.
Reported only: C, C+G, C+V, C+E+G, C+E+V. Note: C's cuts came from 2020-22 (in-sample there)."""
import json
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from . import exploratory_discovery as dsc
from .exploratory_combined import stats
from .signal_fields import LOWVOL_CUT,SLOPE_CUT
from .exploratory_owner_earn import earn_of
from .exploratory_owner_large import large_set
from .exploratory_gc_combo import golden,volume

COHORTS=["C","CE","CG","CV","CEG","CEV"]

def window(rows,calendar,names,first,last,look):
    from .weekly import weekly
    from .exploratory_fair import common_share
    bars={c:b for c,b in weekly(rows,calendar,max(calendar)).items() if common_share(c,names.get(c))}
    big=large_set(bars);bigw=defaultdict(set)
    for w,cs in big.items():
        for c in cs:bigw[c].add(w)
    G=set();V=set()
    for c,b in bars.items():
        for i in range(4,len(b)):
            k=(c,str(b[i]["week"]))
            if golden(b,i):G.add(k)
            if volume(b,i,bigw[c]):V.add(k)
    del bars
    out=defaultdict(list)
    for r in dsc.sample(rows,calendar,names,first,last):
        if not(r["volatility"]<=LOWVOL_CUT and r["slope_20w"]>=SLOPE_CUT):continue
        k=(r["code"],r["week"]);f=dict(E=earn_of(look,r["code"],r["week"]),G=k in G,V=k in V)
        for cb in COHORTS:
            if all(f[x] for x in cb[1:]):out[cb].append(r)
    return {cb:stats(out[cb]) for cb in COHORTS}

def main():
    from .unseen_test import window_loader,SIGNAL_END
    from . import exploratory_events as ev
    from . import dart_multi
    from .exploratory_earnings import earnings_lookup
    look=earnings_lookup(dart_multi.build(dart_multi.load())[0])
    a=window_loader()();res={"2020-04..2022-07":window(a[0],a[1],a[2],"2020-04-01",SIGNAL_END,look)};del a
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();res["2022-08..2026-11"]=window(b[0],b[1],b[2],"2022-08-01","2026-11-30",look);del b
    def ok(w):
        s=w["CE"];return bool(s.get("n",0)>=30 and s["mean_net"]>0 and s["mean_excess"]>0 and s["p_block"]<.05 and s["mean_excess"]>w["C"]["mean_excess"])
    passes=all(ok(w) for w in res.values())
    Path("research/status/exploratory_calm_mix_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered",judged="CE",passes=passes,windows=res,
        warning="Judged C+E only; others reported. Calm cuts in-sample for 2020-22. Not a recommendation."),ensure_ascii=False,default=str,indent=1)+"\n")
    for w,v in res.items():print(w,{c:{x:v[c].get(x) for x in ("n","mean_net","mean_excess","p_block")} for c in COHORTS})
    print("passes",passes)
if __name__=="__main__":main()
