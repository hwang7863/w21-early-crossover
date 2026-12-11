"""Research features from verified, versioned quarterly financial statements.
Amounts must be standalone quarter amounts, same currency and statement scope.
available_on is first conservatively usable trading date, not fiscal period end.
Never backdate restatements. No predictions or automatic exclusions.
"""
from math import isfinite

def features(records, code, asof, scope="CFS", require_verified=True):
    known={}
    for x in records:
        if x["code"]!=code or x["scope"]!=scope or x["available_on"]>asof: continue
        if not x.get("receipt") or (require_verified and not x.get("verified")): continue
        if x.get("period_basis")!="standalone_quarter" or not x.get("currency"): continue
        y,q=x["year"],x["quarter"]
        if q not in (1,2,3,4): raise ValueError("invalid quarter")
        k=y*4+q-1
        old=known.get(k)
        v=(x["available_on"],x["receipt"])
        if old and v==(old["available_on"],old["receipt"]) and x!=old: raise ValueError("conflicting version")
        if old is None or v>(old["available_on"],old["receipt"]): known[k]=x
    if not known: return dict(status="unverified",research_only=True)
    k=max(known); cur=known[k]; prev=known.get(k-1); yoy=known.get(k-4)
    def num(x,key):
        if x is None or x.get("currency")!=cur["currency"] or x.get(key) is None: return None
        try: v=float(x[key])
        except (ValueError,TypeError,OverflowError): return None
        return v if isfinite(v) else None
    def turn(a,b):
        return None if a is None or b is None else a>0 and b<0
    def growth(a,b):
        return None if a is None or b is None or b<=0 else a/b-1
    op=num(cur,"operating_profit"); sales=num(cur,"revenue")
    prior=num(prev,"operating_profit"); lastyear=num(yoy,"operating_profit")
    equity=num(cur,"equity")
    return dict(status="reported",year=cur["year"],quarter=cur["quarter"],scope=scope,
        operating_profit=op,revenue=sales,positive_operating_profit=None if op is None else op>0,
        turnaround_qoq=turn(op,prior),turnaround_yoy=turn(op,lastyear),
        operating_growth_yoy=growth(op,lastyear),revenue_growth_yoy=growth(sales,num(yoy,"revenue")),
        operating_margin=op/sales if op is not None and sales is not None and sales>0 else None,
        negative_equity=None if equity is None else equity<0,
        evidence=[dict(receipt=x["receipt"],available_on=x["available_on"]) for x in (cur,prev,yoy) if x is not None],
        verified=require_verified, research_only=True)
