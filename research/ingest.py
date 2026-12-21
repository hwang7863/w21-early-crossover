"""Read-only ingestion from a local SQLite export of private D1.
Raw KRX OHLC is not presumed adjusted. No network or credentials.
"""
import sqlite3,json,gzip
from .codec import expand
from pathlib import Path
from datetime import datetime
from decimal import Decimal,InvalidOperation

FIELDS={"open":"TDD_OPNPRC","high":"TDD_HGPRC","low":"TDD_LWPRC","close":"TDD_CLSPRC","turnover":"ACC_TRDVAL"}
EXTRA_FIELDS={"krx_change":"CMPPREVDD_PRC","krx_change_rate":"FLUC_RT","listed_shares":"LIST_SHRS"}

def number(v):
    try:
        d=Decimal(str(v).replace(",",""))
        if d.is_finite(): return d
    except (InvalidOperation,ValueError): pass
    raise ValueError("invalid numeric field")

def decode_snapshot(market, trade_date, payload, row_count, packed=False):
    if market not in ("KOSPI","KOSDAQ"): raise ValueError("unknown market")
    day=datetime.strptime(trade_date,"%Y%m%d").date()
    if packed: payload=gzip.decompress(payload)
    rows=json.loads(payload)
    if isinstance(rows,dict): rows=expand(rows)
    if not isinstance(rows,list) or len(rows)!=row_count: raise ValueError("row count mismatch")
    seen=set()
    for x in rows:
        if str(x["BAS_DD"])!=trade_date: raise ValueError("date mismatch")
        code=x["ISU_CD"]
        if not isinstance(code,str) or not code or code in seen: raise ValueError("invalid/duplicate code")
        seen.add(code)
        result=dict(date=day,market=market,code=code,name=x.get("ISU_NM"),price_basis="raw_unadjusted_or_unknown",source="KRX")
        try:
            result.update({k:number(x[v]) for k,v in FIELDS.items()})
            o,h,l,c,t=(result[k] for k in FIELDS)
            result["quality"]="ok_raw" if min(o,h,l,c)>0 and h>=max(o,c) and l<=min(o,c) and t>=0 else "invalid_or_nontrading"
        except (KeyError,ValueError):
            result["quality"]="missing_or_invalid_fields"
        # Optional KRX evidence for corporate-action adjustment; absent or malformed values stay None.
        for key,field in EXTRA_FIELDS.items():
            try: result[key]=number(x[field]) if field in x and x[field] not in (None,"","-") else None
            except ValueError: result[key]=None
        yield result

def iter_export(path):
    uri=Path(path).resolve().as_uri()+"?mode=ro"
    with sqlite3.connect(uri,uri=True) as db:
        cur=db.execute("""SELECT market,trade_date,payload,row_count,0 FROM raw_daily
                          UNION ALL SELECT market,trade_date,payload,row_count,1 FROM packed_daily
                          ORDER BY trade_date,market""")
        seen=set()
        for market,day,payload,n,packed in cur:
            if (market,day) in seen: raise ValueError("duplicate daily snapshot")
            seen.add((market,day))
            yield from decode_snapshot(market,day,payload,n,bool(packed))

def require_adjusted(rows):
    """Gate only; caller must provide independently verified corporate-action lineage."""
    for row in rows:
        if row.get("price_basis")!="verified_adjusted" or not row.get("adjustment_source") or row.get("quality")!="ok_adjusted":
            raise ValueError("unverified adjusted price; backtest blocked")
        yield row
