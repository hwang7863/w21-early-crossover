"""Owner's holdings check (2026-12-14). The owner lists stocks actually bought in research/holdings.json; each night this
applies the existing rules to them and writes research/status/holdings_check.json. No order is ever placed.

Per holding (bought at buy_price on buy_date; the buy day itself counts as session 0, as in breakout.simulate):
  sell_target   high reached +20% net of the 0.5% cost (simulate's target)
  sell_stop     a completed week closed at or below the weekly stop (default -7%); sell at the next open
  sell_time     30 sessions held
  hold          otherwise, with notes: the +15% zone statistics (exploratory_halfway, by earnings class) and
                "switch review" only when the holding is stagnant (10+ sessions, below +5%) AND a fresh forward-log
                uptrend_rebreak signal is a leader with improving earnings (exploratory_switch: switching otherwise hurt).
Also lists this week's uptrend_rebreak candidates from the forward log with target and stop prices.
Raw prices (as the forward log). Decision support only; the owner decides."""
import json
from datetime import datetime,timezone,date,timedelta
from pathlib import Path
from collections import defaultdict
from .exploratory_breakout import simulate,COST,HOLD
from .weekly import week_end,last_completed,CLOSED

HOLDINGS=Path("research/holdings.json");OUT=Path("research/status/holdings_check.json")
STOPS={"w7":.07,"w10":.10}

def halfway_note(earnings,halfway):
    if not halfway:return None
    g=halfway.get("uptrend_rebreak",{}).get("earnings_improving",{})
    s=g.get("yes" if earnings=="improving" else "no")
    if not s or not s.get("n"):return None
    return dict(group="earnings_improving" if earnings=="improving" else "earnings_not_improving",n=s["n"],
        reach20=s["reach20"],sell_now_mean=s["sell_now_mean"],hold_mean=s["hold_mean"])

def check(h,series,calendar,pos,asof,earnings=None,switch_candidates=(),halfway=None):
    d=date.fromisoformat(h["buy_date"]);buy=float(h["buy_price"]);stop=STOPS[h.get("stop","w7")]
    k=next((i for i,x in enumerate(series) if x["date"]==d),None)
    if k is None:return dict(action="no_data",note="buy date not in price data yet")
    last=series[-1];ret=last["close"]/buy-1;held=len(series)-1-k
    target=buy*1.2/(1-COST);stop_price=buy*(1-stop)
    out=dict(name=h.get("name"),code=h["code"],buy_date=h["buy_date"],buy_price=buy,last_date=str(last["date"]),last_close=last["close"],
        return_now=ret,sessions_held=held,sessions_left=max(0,HOLD-held),target_price=round(target),weekly_stop_price=round(stop_price),
        earnings=earnings)
    o=simulate(series,k,buy,("weekly",stop),pos,calendar)
    if o["status"]=="measured":
        x=series[k+o["sessions"]]
        reason={"target":"sell_target","target_gap":"sell_target","weekly_stop":"sell_stop","time":"sell_time"}.get(o["reason"],o["reason"])
        return dict(out,action=reason,exit_date=str(x["date"]),exit_net=o["net"])
    # a completed week (Friday data) closing at/below the stop: sell at the next session's open
    if last["date"].weekday()==4 and held>=0 and last["close"]<=stop_price:
        return dict(out,action="sell_stop",note="week closed at or below the stop; sell at the next open")
    if held>=HOLD:return dict(out,action="sell_time")
    notes=[]
    if ret>=.15:
        hn=halfway_note(earnings,halfway)
        if hn:notes.append(dict(kind="plus15_zone",**hn))
    stagnant=held>=10 and ret<.05
    if stagnant:
        notes.append(dict(kind="stagnant"))
        better=[c for c in switch_candidates if c["code"]!=h["code"]]
        if better:return dict(out,action="switch_review",notes=notes,candidates=better)
    return dict(out,action="hold",notes=notes)

def candidates(log,asof):
    """This week's uptrend_rebreak forward-log signals, best cohort first."""
    wk=str(last_completed(asof))
    rows=[e for e in log.get("entries",{}).values() if e["rule"]=="uptrend_rebreak" and e["signal_date"]==wk]
    def rank(e):return (-(e["kind"]=="leader" and bool(e["attention"]) and e.get("earnings")=="improving"),
        -(e["kind"]=="leader" and bool(e["attention"])),-(e["kind"]=="leader" and e.get("earnings")=="improving"),-(e.get("earnings")=="improving"))
    out=[]
    for e in sorted(rows,key=lambda e:(-((e.get("liquidity20") or 0)>=3e9),)+rank(e)):
        out.append(dict(name=e.get("name"),code=e["code"],signal_week=e["signal_date"],kind=e["kind"],attention=bool(e["attention"]),
            earnings=e.get("earnings"),leader_attention=e["kind"]=="leader" and bool(e["attention"]),
            liquidity20=e.get("liquidity20"),calm_trend=e.get("calm_trend"),priority=1 if (e.get("liquidity20") or 0)>=3e9 else 2))
    return out

def freshness(asof,now_kst):
    """Weekdays whose close should be in the data (after 19:30 KST) but is not. Announced closing days (weekly.CLOSED) are skipped; others are not known, so >0 means 'check'."""
    d=now_kst.date() if (now_kst.hour,now_kst.minute)>=(19,30) else now_kst.date()-timedelta(days=1)
    missing=0
    while d>asof:
        if d.weekday()<5 and str(d) not in CLOSED:missing+=1
        d-=timedelta(days=1)
    return dict(data_through=str(asof),missing_weekdays=missing,ok=missing==0)

def scorecard(log,rule="uptrend_rebreak",policy="t20_w10",minimum=30):
    """Live result of closed forward-log entries. Shown only from `minimum` closed entries on."""
    nets=[e["outcomes"][policy]["net"] for e in log.get("entries",{}).values()
          if e["rule"]==rule and e.get("status")=="closed" and e.get("outcomes",{}).get(policy,{}).get("status")=="measured"]
    out=dict(rule=rule,policy=policy,closed=len(nets),minimum=minimum)
    if len(nets)>=minimum:
        out.update(hit_rate=sum(n>0 for n in nets)/len(nets),mean_net=sum(nets)/len(nets),worst=min(nets))
    return out

def main():
    from .live_scan import load_recent
    holdings=json.loads(HOLDINGS.read_text()).get("holdings",[]) if HOLDINGS.exists() else []
    log=json.loads(Path("research/status/forward_log.json").read_text())
    hp=Path("research/status/exploratory_halfway_adjusted.json");halfway=json.loads(hp.read_text()) if hp.exists() else None
    rows,calendar,names,asof,counts,quality=load_recent(weeks=12)
    for x in rows:
        for k in ("open","high","low","close","turnover"):x[k]=float(x[k])
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    for s in by.values():s.sort(key=lambda x:x["date"])
    pos={d:i for i,d in enumerate(calendar)};byname={v:k for k,v in names.items()}
    cands=candidates(log,asof)
    switch=[c for c in cands if c["kind"]=="leader" and c["earnings"]=="improving"]
    from . import dart_multi
    from .exploratory_earnings import earnings_lookup,classify
    look=earnings_lookup(dart_multi.build(dart_multi.load())[0])
    checks=[]
    for h in holdings:
        h=dict(h);h.setdefault("code",byname.get(h.get("name")))
        if not h["code"]:checks.append(dict(name=h.get("name"),action="unknown_stock"));continue
        h.setdefault("name",names.get(h["code"]))
        earn=classify(look(h["code"].split(":")[1],asof.strftime("%Y%m%d")))
        checks.append(check(h,by.get(h["code"],[]),calendar,pos,asof,earn,switch,halfway))
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),data_through=str(asof),holdings=checks,
        candidates_this_week=cands,market_now=log.get("market_now"),
        freshness=freshness(asof,datetime.now(timezone(timedelta(hours=9)))),scorecard=scorecard(log),
        warning="Decision support from the owner's unproven rules; raw prices through the last close; no orders are placed.")
    OUT.write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print(json.dumps(report,ensure_ascii=False,default=str)[:2000])
if __name__=="__main__":main()
