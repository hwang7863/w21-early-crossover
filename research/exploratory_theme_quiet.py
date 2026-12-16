"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-16): owner's 'after a theme rise, quiet within a month — the quiet week is
the signal'. Weekly bars, week i:
  rise   base = lowest low of weeks i-12..i-3; peak = highest high after the base up to i-1, at most 5 weeks before i;
         peak/base - 1 >= 30%
  quiet  mean turnover of weeks i-1..i <= half of the largest weekly turnover from the base week to the peak week;
         week i range (high-low)/close <= 12%; week i close within +-5% of week i-1 close
  holds  week i close >= base + (peak-base)/2
  theme  (theme_quiet only) the median 8-week return of the stock's 10 most co-moving peers >= +10%. Peers: every 13
         weeks, among stocks with 27 weeks of closes and mean weekly turnover >= 15bn KRW, the 10 highest correlations of
         weekly returns over the previous 26 weeks; used for the next 13 weeks only (past data only).
8-week cooldown. quiet_after_rise = the same without the theme condition (secondary)."""
import json
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
from statistics import median
from .exploratory_fair import run_window

THEME={}   # (code, week) -> peer median 8-week return

def quiet_check(b,i):
    if i<13:return None
    lo=min(range(i-12,i-2),key=lambda k:b[k]["low"]);base=b[lo]["low"]
    if not base or lo+1>=i:return None
    p=max(range(lo+1,i),key=lambda k:b[k]["high"]);peak=b[p]["high"]
    if i-p>5 or peak/base-1<.30:return None
    top=max(b[k]["turnover"] for k in range(lo,p+1))
    if (b[i]["turnover"]+b[i-1]["turnover"])/2>top/2:return None
    if (b[i]["high"]-b[i]["low"])/b[i]["close"]>.12 or abs(b[i]["close"]/b[i-1]["close"]-1)>.05:return None
    if b[i]["close"]<base+(peak-base)/2:return None
    return dict(rise=peak/base-1,weeks_since_peak=i-p,quiet_ratio=(b[i]["turnover"]+b[i-1]["turnover"])/2/top)

def patterns_for(code):
    def f(bars):
        out=[];last={"quiet_after_rise":-99,"theme_quiet":-99}
        for i in range(13,len(bars)):
            if any((bars[k]["week"]-bars[k-1]["week"]).days!=7 for k in range(i-12,i+1)):continue
            q=quiet_check(bars,i)
            if not q:continue
            names=["quiet_after_rise"]
            t=THEME.get((code,bars[i]["week"]))
            if t is not None and t>=.10:names.append("theme_quiet")
            for n in names:
                if i-last[n]>8:out.append((i,n,dict(q,theme_peer_8w=t)));last[n]=i
        return out
    return f

def build_theme(bars_by_code):
    import numpy as np
    weeks=sorted({b["week"] for bs in bars_by_code.values() for b in bs})
    close={c:{b["week"]:b["close"] for b in bs} for c,bs in bars_by_code.items()}
    turn={c:{b["week"]:b["turnover"] for b in bs} for c,bs in bars_by_code.items()}
    THEME.clear()
    for r in range(26,len(weeks),13):
        win=weeks[r-26:r+1]
        codes=[c for c in close if all(w in close[c] for w in win) and sum(turn[c][w] for w in win)/27>=15e9]
        if len(codes)<20:continue
        M=np.array([[close[c][w] for w in win] for c in codes],dtype=float)
        R=M[:,1:]/M[:,:-1]-1
        C=np.corrcoef(R);np.fill_diagonal(C,-2);C=np.nan_to_num(C,nan=-2)
        peers={codes[k]:[codes[j] for j in np.argsort(-C[k])[:10]] for k in range(len(codes))}
        for w in weeks[r+1:r+14]:
            wi=weeks.index(w)
            if wi<8:continue
            w8=weeks[wi-8]
            for c,ps in peers.items():
                rets=[close[p][w]/close[p][w8]-1 for p in ps if w in close[p] and w8 in close[p]]
                if len(rets)>=5:THEME[(c,w)]=median(rets)

def main():
    from . import exploratory_pullback as pb
    from .weekly import weekly
    from .unseen_test import window_loader,PRICE_END,SIGNAL_END
    import research.exploratory_pullback as mod
    orig_patterns=pb.patterns
    current={}
    def wrap_load(f):
        def g(*a,**k):
            r=f(*a,**k);rows,calendar,names=r[0],r[1],r[2];current["names"]=names
            asof=min(pb.END,max(calendar));build_theme(weekly(rows,calendar,asof));return r
        return g
    # build_events loops over bars by code; give patterns() the code via a weekly() wrapper order: patch per call
    def patched_build():
        bars_seen={}
        orig_weekly=mod.weekly
        def wk(*a,**k):
            out=orig_weekly(*a,**k);bars_seen.update({id(v):c for c,v in out.items()});return out
        mod.weekly=wk
        mod.patterns=lambda bars,cooldown=pb.COOLDOWN:orig_patterns(bars,cooldown)+patterns_for(bars_seen.get(id(bars)))(bars)
        try:return pb.build_events()
        finally:mod.weekly=orig_weekly;mod.patterns=orig_patterns
    res={}
    pb.load=wrap_load(pb.load)
    ev,cal,pos,by=patched_build()
    res["2022-08..2026-11"]={p:run_window(ev,cal,by,pos,current["names"],lambda e:e["week"]>SIGNAL_END,pattern=p) for p in ("theme_quiet","quiet_after_rise")}
    del ev,by
    pb.load=wrap_load(window_loader());pb.END=PRICE_END
    ev,cal,pos,by=patched_build()
    res["2020-04..2022-07"]={p:run_window(ev,cal,by,pos,current["names"],lambda e:e["week"]<=SIGNAL_END,pattern=p) for p in ("theme_quiet","quiet_after_rise")}
    del ev,by
    verdict={f"{p}|{pol}":all(r[p][pol]["mean"] is not None and r[p][pol]["mean"]>0 and r[p][pol]["matched"]["beats"] for r in res.values())
             for p in ("theme_quiet","quiet_after_rise") for pol in ("t20_w10","t20_w7")}
    Path("research/status/exploratory_theme_quiet_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered_in_sample",windows=res,verdict=verdict,
        warning="Theme = co-moving peers, not named themes. In-sample. Not a recommendation."),ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(verdict))
if __name__=="__main__":main()
