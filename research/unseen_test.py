"""PRE-REGISTERED unseen-period test (VALIDATION_PROTOCOL 2026-12-13, pass rule per the owner's option 1 decision).

Prices 2019-01-02 .. 2022-10-31 (exits need about 30 sessions after the window). Signals: from the first week the 60-week
line exists to 2022-07-31. Prices before 2021-06 were never read by any study; no study produced a signal before 2022-08.
Corporate-action factors are derived inside this window by the same KRX base-price method (price_adjustment.analyze).
Frozen rules (no re-tuning):
  R1 uptrend_rebreak + attention + earnings improving + market up (index above its 100-day mean), weekly -10%
  R2 uptrend_rebreak + leader + attention, weekly -7%
  R3 uptrend_rebreak alone (stop not named in the registration: weekly -10% as in the pullback study, -7% also shown)
Exit unchanged: +20% sell all, 30 sessions, 0.5% cost, next-session open entry. Earnings point-in-time from dart_multi.
Pass (owner's option 1): mean net > 0 AND mean beats 95% of 2,000 random same-market draws (p < 0.05). Also reported:
profitable share (the originally registered > 50% condition), hit rate, compounded path vs random, by year.
Fewer than 20 trades = "too few to judge". Reference only: equal-weight index of all stocks (our own proxy, not the
official KOSPI/KOSDAQ index) held over the same window."""
import json
from datetime import date,datetime,timezone
from pathlib import Path
from . import exploratory_events as ev
from . import exploratory_pullback as pb
from .exploratory_proof import baseline,stats
from .exploratory_breakout import sequential
from .exploratory_user_exits import index_trend

PRICE_START=date(2019,1,1);PRICE_END=date(2022,10,31);SIGNAL_END="2022-07-31";MIN_TRADES=20
RULES={
    "R1_attention_earnings_market_w10":(lambda e:bool(e["attention"]) and e["earnings"]=="improving" and e.get("index_above_ma100") is True,"t20_w10"),
    "R2_leader_attention_w7":(lambda e:e["kind"]=="leader" and bool(e["attention"]),"t20_w7"),
    "R3_uptrend_alone_w10":(lambda e:True,"t20_w10"),
    "R3_uptrend_alone_w7":(lambda e:True,"t20_w7")}

def window_loader():
    def load(keep=(),adjusted=None):
        from .price_adjustment import KEEP,analyze,apply_factors
        ev.START,ev.END,ev.LAST=PRICE_START,PRICE_END,PRICE_END
        rows,calendar,names,quality,unpaired=ev.load(keep=KEEP,adjusted=False)
        factors=analyze(rows,calendar)["factors"]
        n=apply_factors(rows,factors)
        for x in rows:
            for k in KEEP:x.pop(k,None)
        window_loader.info=dict(factors=len(factors),rows_adjusted=n,first_session=str(calendar[0]),last_session=str(calendar[-1]),
            sessions=len(calendar),unpaired_dates=unpaired)
        return rows,calendar,names,quality,unpaired
    return load

def judge(trades,base):
    s=stats([t["outcomes"][t["policy"]]["net"] for t in trades])
    if s["n"]<MIN_TRADES:return dict(s,verdict="too_few_to_judge")
    ok=s["mean"]>0 and base["p_mean"]<.05
    return dict(s,verdict="pass" if ok else "fail",original_profit_share_condition=s["profit_share"]>.5)

def main():
    pb.load=window_loader();pb.END=PRICE_END
    events,calendar,pos,by=pb.build_events()
    events=[e for e in events if e["pattern"]=="uptrend_rebreak" and e["week"]<=SIGNAL_END]
    out={}
    for name,(keep,pol) in RULES.items():
        trades=[dict(e,policy=pol) for e in events if keep(e) and e["outcomes"][pol]["status"]=="measured"]
        base=baseline(trades,by,calendar,pos) if trades else None
        years={y:stats([t["outcomes"][pol]["net"] for t in trades if t["entry_date"][:4]==y]) for y in sorted({t["entry_date"][:4] for t in trades})}
        out[name]=dict(policy=pol,result=judge(trades,base) if base else dict(n=0,verdict="too_few_to_judge"),random_baseline=base,by_year=years,
            compounded=sequential([dict(t,outcomes={"p":t["outcomes"][pol]}) for t in trades],calendar,"p") if trades else None,
            first_signal=min((t["week"] for t in trades),default=None),last_signal=max((t["week"] for t in trades),default=None))
    first=min((e["entry_date"] for e in events),default=None);last=SIGNAL_END
    ref={}
    if first:
        rows=[x for s in by.values() for x in s];tr=index_trend(rows,calendar)
        for m,(days,levels) in tr.items():
            i=next(k for k,d in enumerate(days) if str(d)>=first);j=max(k for k,d in enumerate(days) if str(d)<=last)
            ref[m]=dict(start=str(days[i]),end=str(days[j]),equal_weight_return=levels[j]/levels[i]-1)
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_unseen_test",
        registered="2026-12-13 (pass rule per owner option 1, also 2026-12-13, before any result)",
        price_window=[str(PRICE_START),str(PRICE_END)],signal_end=SIGNAL_END,data=window_loader.info,
        uptrend_signals=len(events),rules=out,reference_equal_weight_index=ref,
        warning="Run once as registered. Current-company sector map and earnings (survivorship gap); earnings unverified. "
                "Equal-weight index is our own proxy, not the official index. Not a recommendation.")
    Path("research/status/unseen_test_adjusted.json").write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps({k:v["result"] for k,v in out.items()},ensure_ascii=False,default=str),json.dumps(ref,default=str))
if __name__=="__main__":main()
