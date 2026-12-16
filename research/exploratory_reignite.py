"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-16): the owner's 'rise, settle, re-ignite' from five chart examples
(지씨지놈 2026-09, 한라캐스트 / 클로봇 / 미래에셋벤처투자 2026-11, 삼성전기 weaker). Weekly bars, week i:
  base    = lowest low of weeks i-25..i-10 (the low before the first rise)
  peak    = highest high after the base week up to i-1;  rise = peak/base - 1 >= 40%
  settle  = lowest low after the peak week up to i-1;  gave back (peak-settle)/(peak-base) >= 35% (no upper limit)
  ignite  = week i turnover >= 3x the mean of weeks i-3..i-1 and week i close >= 10% above week i-1 close
  not late= week i close <= peak x 1.15
8-week cooldown. Entry next session's open; exits and the fair-test universe, controls and block bootstrap as before."""
import json
from datetime import datetime,timezone
from pathlib import Path
from .exploratory_fair import run_window

def reignite(bars,cooldown=8):
    out=[];last=-99
    for i in range(26,len(bars)):
        if any((bars[k]["week"]-bars[k-1]["week"]).days!=7 for k in range(i-25,i+1)):continue
        info=check(bars,i)
        if info and i-last>cooldown:out.append((i,"rise_settle_reignite",info));last=i
    return out

def check(b,i):
    lo=min(range(i-25,i-9),key=lambda k:b[k]["low"]);base=b[lo]["low"]
    if not base or lo+1>=i:return None
    p=max(range(lo+1,i),key=lambda k:b[k]["high"]);peak=b[p]["high"]
    if peak/base-1<.40 or p+1>i:return None
    settle=min(b[k]["low"] for k in range(p,i))
    gave=(peak-settle)/(peak-base)
    t3=sum(b[k]["turnover"] for k in range(i-3,i))/3
    if gave<.35 or not t3 or b[i]["turnover"]<3*t3:return None
    if b[i]["close"]<b[i-1]["close"]*1.10 or b[i]["close"]>peak*1.15:return None
    return dict(rise=peak/base-1,gave_back=gave,volume_x=b[i]["turnover"]/t3,vs_peak=b[i]["close"]/peak-1)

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
    res["2022-08..2026-11"]=run_window(ev,cal,by,pos,captured["names"],lambda e:e["week"]>SIGNAL_END,pattern="rise_settle_reignite")
    examples=[dict(name=e["name"],week=e["week"],net_w10=e["outcomes"]["t20_w10"].get("net")) for e in ev if e["pattern"]=="rise_settle_reignite"
              and e["name"] in ("지씨지놈","한라캐스트","클로봇","미래에셋벤처투자","삼성전기")]
    del ev,by
    pb.load=capture(window_loader());pb.END=PRICE_END
    ev,cal,pos,by=pb.build_events()
    res["2020-04..2022-07"]=run_window(ev,cal,by,pos,captured["names"],lambda e:e["week"]<=SIGNAL_END,pattern="rise_settle_reignite");del ev,by
    verdict={pol:all(r[pol]["mean"] is not None and r[pol]["mean"]>0 and r[pol]["matched"]["beats"] for r in res.values()) for pol in ("t20_w10","t20_w7")}
    Path("research/status/exploratory_reignite_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered_in_sample",windows=res,verdict=verdict,owner_examples_found=examples,
        warning="Rule drawn from five 2026 owner examples; 2022-26 contains them. Not a recommendation."),ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(verdict),json.dumps(examples,ensure_ascii=False,default=str))
if __name__=="__main__":main()
