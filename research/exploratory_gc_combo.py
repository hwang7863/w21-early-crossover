"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-19): owner, "골든크로스에 실적+거래대금증가+테마는? 순서는 너가 괜찮은 순서로
실험 후 제일 나은 수익선에서 찾아". Weekly week i, base = golden cross:
  G  golden cross: the 5-week line rises above both the 10- and 20-week lines this week (not above the higher one last week)
  E  earnings improving by week i's Friday (dart_multi; operating profit up YoY or turned positive; unknown = no)
  V  a volume week in i-3..i: turnover >= 3x the 4 prior weeks (1.5x for that week's top-200 stocks)
  T  theme: the median 8-week return of the stock's 10 most co-moving liquid stocks >= +10% (exploratory_theme_quiet's
     construction, past data only)
Combos: G, G+E, G+V, G+T, G+E+V, G+E+T, G+V+T, G+E+V+T (all eight reported in both windows).
Selection uses 2020-04..2022-07 only: the combo with n >= 30 and the highest t-value of mean excess. That one combo is
then judged once on 2022-08..2026-11: passes if n >= 30, mean net > 0, mean excess > 0, week-block p < 0.05.
Entry next open; outcomes = exploratory_discovery.sample."""
import json
from collections import defaultdict
from datetime import date,datetime,timezone
from itertools import combinations
from pathlib import Path
from statistics import mean,median,pstdev
from . import exploratory_discovery as dsc
from . import exploratory_owner_v3 as v3
from .exploratory_owner_earn import earn_of,VOL_SMALL,VOL_LARGE
from .exploratory_owner_large import large_set
from .exploratory_theme_wave2 import peer_groups

COMBOS=["G"]+["G"+"".join(c) for n in (1,2,3) for c in combinations("EVT",n)]

def _ma(c,k,n):return sum(c[k-n+1:k+1])/n

def golden(b,i):
    if i<21 or any((b[k]["week"]-b[k-1]["week"]).days!=7 for k in range(i-20,i+1)):return False
    c=[x["close"] for x in b];hi=lambda k:max(_ma(c,k,10),_ma(c,k,20))
    return _ma(c,i,5)>hi(i) and _ma(c,i-1,5)<=hi(i-1)

def volume(b,i,large_weeks):
    t=[x["turnover"] for x in b]
    for k in range(max(4,i-3),i+1):
        m4=mean(t[k-4:k]);x=VOL_LARGE if str(b[k]["week"]) in large_weeks else VOL_SMALL
        if m4>0 and t[k]>=x*m4:return True
    return False

def tstat(v):
    if len(v)<2:return 0.0
    s=pstdev(v);return mean(v)/(s/len(v)**.5) if s else 0.0

def window(rows,calendar,names,first,last,look):
    from .weekly import weekly
    from .exploratory_fair import common_share
    allbars=weekly(rows,calendar,max(calendar))
    groups,weeks,close=peer_groups(allbars);wi={w:k for k,w in enumerate(weeks)}
    bars={c:b for c,b in allbars.items() if common_share(c,names.get(c))};del allbars
    big=large_set(bars);bigw=defaultdict(set)
    for w,cs in big.items():
        for c in cs:bigw[c].add(w)
    flags={}
    for c,b in bars.items():
        for i in range(21,len(b)):
            if not golden(b,i):continue
            w=b[i]["week"];f={"V":volume(b,i,bigw[c])}
            g=groups.get((c,w));k=wi.get(w)
            if g and k is not None and k>=8:
                w8=weeks[k-8];r=[close[p][w]/close[p][w8]-1 for p in g[1:] if w in close[p] and w8 in close[p]]
                f["T"]=len(r)>=5 and median(r)>=.10
            else:f["T"]=False
            flags[(c,str(w))]=f
    del bars,groups,close
    out=defaultdict(list)
    for r in dsc.sample(rows,calendar,names,first,last):
        f=flags.get((r["code"],r["week"]))
        if f is None:continue
        f=dict(f,E=earn_of(look,r["code"],r["week"]))
        for cb in COMBOS:
            if all(f[x] for x in cb[1:]):out[cb].append(r)
    res={}
    for cb in COMBOS:
        s=v3.stats(out[cb]);s["t_excess"]=tstat([r["excess"] for r in out[cb]]);res[cb]=s
    return res

def main():
    from .unseen_test import window_loader,SIGNAL_END
    from . import exploratory_events as ev
    from . import dart_multi
    from .exploratory_earnings import earnings_lookup
    look=earnings_lookup(dart_multi.build(dart_multi.load())[0])
    a=window_loader()();train=window(a[0],a[1],a[2],"2020-04-01",SIGNAL_END,look);del a
    elig=[c for c in COMBOS if train[c].get("n",0)>=30]
    chosen=max(elig,key=lambda c:train[c]["t_excess"]) if elig else None
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();test=window(b[0],b[1],b[2],"2022-08-01","2026-11-30",look);del b
    h=test.get(chosen,{}) if chosen else {}
    passes=bool(chosen and h.get("n",0)>=30 and h["mean_net"]>0 and h["mean_excess"]>0 and h["p_block"]<.05)
    Path("research/status/exploratory_gc_combo_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered_select_then_holdout",chosen=chosen,passes=passes,windows={"2020-04..2022-07 (selection)":train,"2022-08..2026-11 (holdout)":test},
        warning="Chosen on 2020-22 only; 2022-26 used once for the chosen combo, others there are reported only. Not a recommendation."),
        ensure_ascii=False,default=str,indent=1)+"\n")
    print(chosen,passes)
    for w,r in (("train",train),("test",test)):
        print(w,{c:{k:r[c].get(k) for k in ("n","mean_net","mean_excess","p_block","t_excess")} for c in COMBOS})
if __name__=="__main__":main()
