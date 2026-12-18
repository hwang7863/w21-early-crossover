"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-18): owner hypothesis v3 for LARGE stocks only, after v3 failed overall.
Owner: "삼성전기 같이 큰 종목은 3배보다 어느 정도 터진다는 거래대금을 어떻게 잡아?" -> "큰 종목 따로 시험해봐".
Large = in the week of the signal, among the top 200 common shares by mean weekly turnover of the 26 prior weeks.
Same ①②③④ as exploratory_owner_v3 (A: entry next open after the breakout week), except the volume surge for large
stocks is turnover(i) >= 1.5 x the mean of the 4 prior weeks (삼성전기's 12/04 week was 1.51x; one number, set
before any run). Judged: A_large. Because this is a second try after a failure, it passes only if in BOTH windows
n >= 30, mean net > 0, mean excess > 0 and week-block p < 0.01. Reported only: large stocks with breakout+1.5x alone,
and large stocks with the original 3x rule."""
import json
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_owner_v3 as v3

TOP=200;VOL_LARGE=1.5

def large_set(bars):
    """{week: set of codes in the top TOP by mean turnover of the 26 prior weeks}."""
    by=defaultdict(list)
    for c,b in bars.items():
        t=[x["turnover"] for x in b]
        for i in range(26,len(b)):by[str(b[i]["week"])].append((mean(t[i-26:i]),c))
    return {w:{c for _,c in sorted(v,reverse=True)[:TOP]} for w,v in by.items()}

def window(rows,calendar,names,first,last):
    from .weekly import weekly
    from .exploratory_fair import common_share
    bars=weekly(rows,calendar,max(calendar))
    bars={c:b for c,b in bars.items() if common_share(c,names.get(c))}
    big=large_set(bars)
    t15={c:v3.tags(b,VOL_LARGE) for c,b in bars.items()};t30={c:v3.tags(b) for c,b in bars.items()};del bars
    groups=defaultdict(list)
    for r in dsc.sample(rows,calendar,names,first,last):
        if r["code"] not in big.get(r["week"],()):continue
        groups["large_all"].append(r)
        a=t15.get(r["code"],{}).get(r["week"],set());b3=t30.get(r["code"],{}).get(r["week"],set())
        if "A" in a:groups["A_large"].append(r)
        if "A_plain" in a:groups["large_breakout_1_5x"].append(r)
        if "A" in b3:groups["large_A_3x"].append(r)
    out={k:v3.stats(groups[k]) for k in ("large_all","A_large","large_breakout_1_5x","large_A_3x")}
    out["A_large"]["examples"]=[dict(name=r["name"],week=r["week"],net=round(r["net"],3)) for r in sorted(groups["A_large"],key=lambda r:r["week"])[-15:]]
    return out

def latest_scan(rows,calendar,names):
    from .weekly import weekly
    from .exploratory_fair import common_share
    from datetime import timedelta
    bars={c:b for c,b in weekly(rows,calendar,max(calendar)).items() if common_share(c,names.get(c))}
    big=large_set(bars);lw=max(str(b[-1]["week"]) for b in bars.values() if b);cut=str(date.fromisoformat(lw)-timedelta(days=21))
    hits=[dict(code=c,name=names.get(c),week=w) for c,b in bars.items() for w,t in v3.tags(b,VOL_LARGE).items() if w>=cut and "A" in t and c in big.get(w,())]
    return dict(latest_week=lw,recent_signals=sorted(hits,key=lambda h:h["week"]))

def main():
    from .unseen_test import window_loader,SIGNAL_END
    from . import exploratory_events as ev
    ev.START,ev.END,ev.LAST=date(2024,6,1),date.today(),date.today()
    b=ev.load(adjusted=False);latest=latest_scan(b[0],b[1],b[2]);del b
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();res={"2022-08..2026-11":window(b[0],b[1],b[2],"2022-08-01","2026-11-30")};del b
    a=window_loader()();res["2020-04..2022-07"]=window(a[0],a[1],a[2],"2020-04-01",SIGNAL_END);del a
    ok=lambda s:bool(s.get("n",0)>=30 and s["mean_net"]>0 and s["mean_excess"]>0 and s["p_block"]<.01)
    passes=all(ok(w["A_large"]) for w in res.values())
    Path("research/status/exploratory_owner_large_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered",judged="A_large",passes=passes,windows=res,latest=latest,
        warning="Second try after v3 failed; judged at p < 0.01. Latest signals use raw prices and are unproven. Not a recommendation."),
        ensure_ascii=False,default=str,indent=1)+"\n")
    print(passes,json.dumps({w:{k:{x:v[k].get(x) for x in ("n","mean_net","mean_excess","p_block")} for k in ("large_all","A_large","large_breakout_1_5x","large_A_3x")} for w,v in res.items()},default=str))
    print(json.dumps(latest,ensure_ascii=False)[:2000])
if __name__=="__main__":main()
