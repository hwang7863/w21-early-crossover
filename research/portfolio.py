"""Cash-constrained research portfolio, fixed time exit only.
Requires verified adjusted prices and externally verified calendar.
Fractional units model; no leverage, liquidity/fill guarantee or automatic trading.
"""
from collections import defaultdict,Counter
from math import isfinite
from statistics import mean
from .ingest import require_adjusted

def simulate(signals, rows, sessions, *, initial, max_positions, calendar_verified=False, hold=20, cost=.005):
    if not calendar_verified:raise ValueError("calendar unverified")
    if not isfinite(initial) or initial<=0 or not isinstance(max_positions,int) or max_positions<1 or hold<1 or not 0<=cost<1:raise ValueError("invalid assumptions")
    days=sorted(set(sessions))
    if not days:raise ValueError("empty calendar")
    prices={}
    for x in require_adjusted(rows):
        k=x["code"],x["date"]
        if k in prices:raise ValueError("duplicate price")
        prices[k]=x
    pending=defaultdict(set)
    skipped=Counter()
    for s in signals:
        future=[i for i,d in enumerate(days) if d>s["week"]]
        if not future or future[0]+hold>len(days):
            skipped["incomplete_horizon"]+=1
            continue
        pending[future[0]].add(s["code"])
    cash=float(initial); positions={}; curve=[]; trades=[]; peak=cash; mdd=0.
    def bar(code,day):
        b=prices.get((code,day))
        if not b or b.get("tradable") is not True:return None
        try:
            o,h,l,c=map(float,(b["open"],b["high"],b["low"],b["close"]))
            if all(isfinite(x) and x>0 for x in (o,h,l,c)) and h>=max(o,c) and l<=min(o,c):return o,c
        except (KeyError,TypeError,ValueError):pass
        return None
    for i,d in enumerate(days):
        # Enter at open; same-day closing proceeds cannot finance the opening.
        # Deterministic code ordering is a tie-break, not a ranking signal.
        for code in sorted(pending[i]):
            if code in positions:skipped["already_held"]+=1;continue
            if len(positions)>=max_positions:skipped["capacity"]+=1;continue
            b=bar(code,d)
            if not b:skipped["unresolved_entry"]+=1;continue
            budget=cash/(max_positions-len(positions))
            if budget<=0:skipped["cash"]+=1;continue
            positions[code]=dict(entry=i,units=budget/b[0],basis=budget)
            cash-=budget
        for code,p in list(positions.items()):
            b=bar(code,d)
            if not b:
                return dict(status="blocked_unresolved_held_price",date=str(d),code=code,metrics=None,skipped=dict(skipped),research_only=True)
            if i-p["entry"]+1==hold:
                proceeds=p["units"]*b[1]*(1-cost)
                cash+=proceeds
                trades.append(dict(code=code,entry=str(days[p["entry"]]),exit=str(d),net=proceeds/p["basis"]-1))
                del positions[code]
        equity=cash+sum(p["units"]*bar(code,d)[1]*(1-cost) for code,p in positions.items())
        peak=max(peak,equity);mdd=max(mdd,1-equity/peak)
        curve.append(dict(date=str(d),equity=equity,cash=cash,positions=len(positions)))
    if positions:raise ValueError("unclosed positions")
    returns=[x["net"] for x in trades]
    wins=[x for x in returns if x>0];losses=[-x for x in returns if x<0]
    streak=worst=0
    # Same-day exits have no known intraday ordering; use code order for reproducibility.
    for x in returns:
        streak=streak+1 if x<0 else 0;worst=max(worst,streak)
    elapsed=(days[-1]-days[0]).days
    metrics=dict(total_return=cash/initial-1,cagr=(cash/initial)**(365.2425/elapsed)-1 if elapsed>=365 else None,
        mdd=mdd,win_rate=len(wins)/len(returns) if returns else None,payoff=mean(wins)/mean(losses) if wins and losses else None,
        trades=len(trades),max_consecutive_losses=worst)
    return dict(status="research_simulation",metrics=metrics,curve=curve,trades=trades,skipped=dict(skipped),
        initial=initial,max_positions=max_positions,hold=hold,cost=cost,research_only=True,
        warning="Close-marked MDD, fractional units, deterministic code tie-break, modeled costs, no liquidity or fill guarantee. Unresolved entries remain counted.")
