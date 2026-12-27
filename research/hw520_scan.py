"""Preview scan (owner 2026-12-22 "따로비교, 5주선 골든크로스 미너비니 고른조합으로 다시 종목추천해봐"): the HW520 and Minervini
breakout rules exactly as in forward_log.minervini_signals, run on the latest COMPLETED week, plus a waiting list (HW520 shape
except the breakout: trend template true, 5w/20w cross within 4 weeks, close within 5% below the previous 6-week high).
Preview only: official forward-log signals start with the week ending 2026-12-25. Raw prices, owner price rule."""
import json,os
from collections import defaultdict
from datetime import datetime,timezone,timedelta
from pathlib import Path
from . import forward_log as fl
from .live_scan import load_recent
from .weekly import weekly,week_end

def attach_earnings(items,asof,look):
    """Owner 2026-12-27 ("실적은 찾아보고 알려줘야되는거이냐? 그게제일중요한디"): every listed candidate carries its latest DART quarter
    known at asof. Information only; no rule uses it. None = no usable report (e.g. insurers without a comparable account)."""
    from .exploratory_earnings import classify
    for x in items:
        f=look(x["code"].split(":")[1],asof.strftime("%Y%m%d"))
        x["earnings"]=classify(f)
        x["earnings_quarter"]=f and f"{f['year']}Q{f['quarter']}"
        x["operating_growth_yoy"]=f and f.get("operating_growth_yoy");x["revenue_growth_yoy"]=f and f.get("revenue_growth_yoy")

def main():
    rows,calendar,names,asof,counts,quality=load_recent(weeks=80)
    last_week=week_end(asof if asof.weekday()>=4 else asof-timedelta(days=7))
    # Holiday week (e.g. Friday 2026-12-25 closed): the owner may name the week as complete. Allowed only for the week
    # that contains the latest session, so no later data can enter; the observed calendar then holds the whole week.
    named=os.environ.get("W21_WEEK_END","").strip()
    if named:
        from datetime import date
        named=date.fromisoformat(named)
        if week_end(asof)!=named:raise SystemExit(f"W21_WEEK_END {named} is not the week of the latest session {asof}")
        last_week=named
    bars=weekly(rows,calendar,last_week);by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    fl.MINERVINI_START="0000"
    sig=fl.minervini_signals(bars,by,names,last_week,lambda c,w:{})
    # waiting list: same pool and RS, breakout not yet
    from .exploratory_owner_mix import week_features
    from .exploratory_known_algos import tt
    from .exploratory_fair import common_share,features as daily_features,LIQ
    pool=[]
    for code,b in bars.items():
        if not b or b[-1]["week"]!=last_week or not common_share(code,names.get(code)):continue
        i=len(b)-1
        if i<64 or any((b[k]["week"]-b[k-1]["week"]).days!=7 for k in range(i-63,i+1)):continue
        s=sorted((x for x in by[code] if x["date"]<=last_week),key=lambda x:x["date"]);d=daily_features(s,len(s))
        if not d or d["turn"]<LIQ:continue
        f=week_features(b,i)
        if f:f["volatility"]=d["vol"];pool.append((code,s[-1],f))
    pool.sort(key=lambda t:t[2]["r26"]);n=len(pool);wait=[]
    hit={x["code"] for x in sig if x["rule"]!="calm_cross"}
    for k,(code,last,f) in enumerate(pool):
        f["rs"]=100*k/(n-1) if n>1 else 50;sh=last.get("listed_shares")
        if code in hit or not f["w21"] or not tt(f) or not (f["high6"]*.95<=f["close"]<=f["high6"]):continue
        if float(last["close"])<3000 or not sh or float(last["close"])*float(sh)<1e11:continue
        wait.append(dict(code=code,name=names.get(code),close=float(last["close"]),high6=f["high6"],gap_to_high6_pct=round((f["high6"]/f["close"]-1)*100,1),
            rs_week=round(f["rs"],1),market_cap_eok=round(float(last["close"])*float(sh)/1e8)))
    close={c:float(sorted(v,key=lambda x:x["date"])[-1]["close"]) for c,v in by.items()}
    for x in sig:x["close"]=close.get(x["code"])
    from . import dart_multi
    from .exploratory_earnings import earnings_lookup
    attach_earnings(sig+wait,asof,earnings_lookup(dart_multi.build(dart_multi.load())[0]))
    out=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),data_through=str(asof),week=str(last_week),pool=n,
        hw520=[x for x in sig if x["rule"]=="hw520"],minervini_only=[x for x in sig if x["rule"]=="minervini_breakout" and not x["w21_cross4"]],
        calm_cross=[x for x in sig if x["rule"]=="calm_cross"],waiting_hw520=sorted(wait,key=lambda x:x["gap_to_high6_pct"]),note="Preview; not logged. Not a recommendation.")
    Path("research/status/hw520_preview.json").write_text(json.dumps(out,ensure_ascii=False,indent=1,default=str)+"\n")
    print(len(out["hw520"]),len(out["minervini_only"]),len(out["waiting_hw520"]))
if __name__=="__main__":main()
