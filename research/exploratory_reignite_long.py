"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-16, long cycle): the owner's 한국피아이엠 weekly chart
(low 11,300 2025-09 -> high 178,400 2026-03 -> quiet ~9 months -> volume breakout 2026-11). Same shape as
rise_settle_reignite but on the long time scale the 26-week rule could not see. Weekly bars, week i:
  base    = lowest low of weeks i-78..i-20
  peak    = highest high after the base week up to i-12 (the rise ended at least 12 weeks ago); rise >= 100%
  settle  = lowest low after the peak up to i-1; gave back (peak-settle)/(peak-base) between 50% and 100% (kept above base)
  ignite  = week i turnover >= 3x the mean of weeks i-3..i-1 and week i close >= 10% above week i-1 close
  not late= week i close <= peak
8-week cooldown. Entry next session's open; exits, universe, controls and block bootstrap as rise_settle_reignite."""
import json
from datetime import datetime,timezone
from pathlib import Path
from .exploratory_fair import run_window

NAME="long_rise_settle_reignite"
def reignite(bars,cooldown=8):
    out=[];last=-99
    for i in range(79,len(bars)):
        if any((bars[k]["week"]-bars[k-1]["week"]).days!=7 for k in range(i-78,i+1)):continue
        info=check(bars,i)
        if info and i-last>cooldown:out.append((i,NAME,info));last=i
    return out

def check(b,i):
    lo=min(range(i-78,i-19),key=lambda k:b[k]["low"]);base=b[lo]["low"]
    if not base or lo+1>i-12:return None
    p=max(range(lo+1,i-11),key=lambda k:b[k]["high"]);peak=b[p]["high"]
    if peak/base-1<1.0:return None
    settle=min(b[k]["low"] for k in range(p,i))
    gave=(peak-settle)/(peak-base)
    t3=sum(b[k]["turnover"] for k in range(i-3,i))/3
    if not .50<=gave<1.0 or not t3 or b[i]["turnover"]<3*t3:return None
    if b[i]["close"]<b[i-1]["close"]*1.10 or b[i]["close"]>peak:return None
    return dict(rise=peak/base-1,gave_back=gave,volume_x=b[i]["turnover"]/t3,vs_peak=b[i]["close"]/peak-1,weeks_since_peak=i-p)

def main():
    from . import exploratory_pullback as pb
    from .unseen_test import window_loader,PRICE_END,SIGNAL_END
    orig=pb.patterns
    pb.patterns=lambda bars,cooldown=pb.COOLDOWN:orig(bars,cooldown)+reignite(bars)
    captured={}
    def capture(f):
        def g(*a,**k):
            r=f(*a,**k);captured["names"]=r[2];return r
        return g
    res={};examples=[]
    pb.load=capture(pb.load)
    ev,cal,pos,by=pb.build_events()
    res["2022-08..2026-11"]=run_window(ev,cal,by,pos,captured["names"],lambda e:e["week"]>SIGNAL_END,pattern=NAME)
    examples=[dict(name=e["name"],week=e["week"],net_w10=e["outcomes"]["t20_w10"].get("net")) for e in ev if e["pattern"]==NAME
              and e["name"] in ("한국피아이엠","하이젠알앤엠","지씨지놈","한라캐스트","클로봇","미래에셋벤처투자")]
    del ev,by
    pb.load=capture(window_loader());pb.END=PRICE_END
    ev,cal,pos,by=pb.build_events()
    res["2020-04..2022-07"]=run_window(ev,cal,by,pos,captured["names"],lambda e:e["week"]<=SIGNAL_END,pattern=NAME);del ev,by
    verdict={pol:all(r[pol]["mean"] is not None and r[pol]["mean"]>0 and r[pol]["matched"]["beats"] for r in res.values()) for pol in ("t20_w10","t20_w7")}
    Path("research/status/exploratory_reignite_long_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered_in_sample",windows=res,verdict=verdict,owner_examples_found=examples,
        warning="Rule drawn from the owner 한국피아이엠 chart; 2022-26 contains it. Needs 79 weeks of history, so the first weeks of each window have no signals. Not a recommendation."),ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(verdict),json.dumps(examples,ensure_ascii=False,default=str))
if __name__=="__main__":main()
