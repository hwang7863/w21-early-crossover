"""Corporate-action adjustment factors derived from KRX's own base prices.

On a normal session KRX reports change = close - previous close. After a split, bonus or
rights issue, consolidation etc. KRX resets the base price, so base = close - change differs
from the previous close. factor = base / previous close is the exchange's adjustment ratio.
Independent check: listed shares (LIST_SHRS) should move by about 1/factor for splits,
consolidations and bonus issues. Rights issues and dividends can change the base without an
immediate share change, so they are kept as single-source evidence.

Backward-adjusted price on day t = raw price * product of factors of events after t.
Nothing here alters existing studies; it writes factors and an audit report only.
"""
import json
from collections import Counter,defaultdict
from datetime import datetime,timezone
from math import isfinite,prod
from pathlib import Path

KEEP=("krx_change","krx_change_rate","listed_shares")
MINOR=.001          # |factor-1| at or below this is tick rounding, not an action
SHARE_TOLERANCE=.05 # relative tolerance between 1/factor and the listed-share ratio
BAND=(.69,1.31)     # same continuity band as research.price_audit
APPLIED=("verified_base_and_shares","base_only_shares_unchanged","base_and_shares_disagree","base_only_shares_missing")

def signed_change(row):
    c=row.get("krx_change");r=row.get("krx_change_rate")
    if c is None:return None
    # Guard against an unsigned change field: take the sign from the change rate when they disagree.
    if r is not None and c>0 and r<0:return -c
    return c

NOISE=.02          # small base drift across untraded sessions with no share change is quote drift, not an action

def events_for(series,session_index=None):
    """series: one stock's rows sorted by date. Returns per-session evidence where base != previous close.
    session_index maps date -> position in the observed calendar, to detect untraded gaps."""
    out=[];normal=0;checked=0;missing=0
    for a,b in zip(series,series[1:]):
        gap=None if session_index is None else session_index[b["date"]]-session_index[a["date"]]-1
        ch=signed_change(b)
        if ch is None:missing+=1;continue
        base=b["close"]-ch
        if not (isfinite(base) and base>0 and a["close"]>0):missing+=1;continue
        checked+=1
        factor=base/a["close"]
        if abs(factor-1)<=MINOR:normal+=1;continue
        shares=None
        if a.get("listed_shares") and b.get("listed_shares"):shares=b["listed_shares"]/a["listed_shares"]
        share_change=shares is not None and abs(shares-1)>MINOR
        if share_change and abs(shares*factor-1)<=SHARE_TOLERANCE:kind="verified_base_and_shares"
        elif shares is not None and not share_change and gap and abs(factor-1)<NOISE:kind="gap_quote_drift"
        elif shares is not None and not share_change:kind="base_only_shares_unchanged"
        elif shares is not None:kind="base_and_shares_disagree"
        else:kind="base_only_shares_missing"
        out.append(dict(date=str(b["date"]),prev_date=str(a["date"]),untraded_sessions_between=gap,prev_close=a["close"],base=base,factor=factor,share_ratio=shares,kind=kind))
    return out,dict(checked=checked,normal=normal,missing_fields=missing)

def adjusted_closes(series,events):
    """Backward-adjust: multiply each close by the factors of all later events."""
    factor_on={e["date"]:e["factor"] for e in events if e["kind"] in APPLIED}
    out=[];cum=1.0
    for x in reversed(series):
        out.append(x["close"]*cum)
        cum*=factor_on.get(str(x["date"]),1.0)
    return list(reversed(out))

def discontinuities(series,closes):
    return [str(b["date"]) for a,b,ca,cb in zip(series,series[1:],closes,closes[1:]) if not BAND[0]<=cb/ca<=BAND[1]]

def analyze(rows,calendar=None):
    session_index={d:i for i,d in enumerate(calendar)} if calendar else None
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    stats=Counter();kinds=Counter();factors=[];stocks={}
    raw_flagged=adj_flagged=explained=introduced=0
    for code,series in by.items():
        series.sort(key=lambda x:x["date"])
        ev,s=events_for(series,session_index)
        stats.update(s)
        kinds.update(e["kind"] for e in ev)
        raw=discontinuities(series,[x["close"] for x in series])
        adj=discontinuities(series,adjusted_closes(series,ev))
        raw_flagged+=bool(raw);adj_flagged+=bool(adj)
        explained+=len(set(raw)-set(adj));introduced+=len(set(adj)-set(raw))
        if ev or raw:
            stocks[code]=dict(events=len(ev),raw_discontinuities=raw,adjusted_discontinuities=adj)
        for e in ev:factors.append(dict(code=code,**e))
    return dict(field_check=dict(stats),event_kinds=dict(kinds),stocks_checked=len(by),
        raw_flagged_stocks=raw_flagged,adjusted_flagged_stocks=adj_flagged,
        raw_discontinuities_explained=explained,discontinuities_introduced=introduced,
        stocks=stocks,factors=factors)

def apply_factors(rows,factors):
    """Backward-adjust OHLC in place with applied-kind factors. Turnover (currency value) is unchanged.
    Each row is multiplied by the product of factors of events dated after the row."""
    from bisect import bisect_right
    by=defaultdict(list)
    for f in factors:
        if f["kind"] in APPLIED:by[f["code"]].append((f["date"],f["factor"]))
    suffix={}
    for code,ev in by.items():
        ev.sort()
        dates=[d for d,_ in ev];cum=[1.0]*(len(ev)+1)
        for i in range(len(ev)-1,-1,-1):cum[i]=cum[i+1]*ev[i][1]
        suffix[code]=(dates,cum)
    adjusted=0
    for x in rows:
        if x["code"] not in suffix:continue
        dates,cum=suffix[x["code"]]
        m=cum[bisect_right(dates,str(x["date"]))]
        if m!=1.0:
            for k in ("open","high","low","close"):x[k]*=m
            adjusted+=1
        x["price_basis"]="krx_base_adjusted"
    return adjusted

def price_basis():
    """W21_PRICE_BASIS=adjusted switches studies to adjusted prices and separate output files."""
    import os
    basis=os.environ.get("W21_PRICE_BASIS","raw")
    if basis not in ("raw","adjusted"):raise ValueError("W21_PRICE_BASIS must be raw or adjusted")
    return basis

def load_factors():
    r=json.loads((Path("research/status")/"price_adjustment.json").read_text())
    if not r.get("factors"):raise ValueError("no adjustment factors; run research.price_adjustment first")
    return r["factors"],r["checked_at_utc"],r["observed_calendar_end"]

def main():
    from .exploratory_events import load
    rows,calendar,names,quality,unpaired=load(keep=KEEP)
    present={k:sum(x[k] is not None for x in rows) for k in KEEP}
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="exploratory_evidence",
        method="KRX base price = close - CMPPREVDD_PRC; factor = base / previous close; cross-checked with LIST_SHRS",
        observed_sessions=len(calendar),observed_calendar_start=str(calendar[0]),observed_calendar_end=str(calendar[-1]),
        rows=len(rows),field_presence=present,parameters=dict(minor=MINOR,noise=NOISE,share_tolerance=SHARE_TOLERANCE,band=BAND,applied_kinds=APPLIED),
        adjusted_prices_verified=False,
        warning="Factors come from KRX base prices in the collected snapshots. Two-source agreement (base price and listed shares) is stronger evidence than base-only events. Not yet reconciled with DART notices; existing studies still use raw prices.")
    if not present["krx_change"]:
        report.update(status="fields_unavailable")
    else:
        report.update(analyze(rows,calendar))
    (Path("research/status")/"price_adjustment.json").write_text(json.dumps(report,ensure_ascii=False,default=str,separators=(",",":"))+"\n")

if __name__=="__main__":main()
