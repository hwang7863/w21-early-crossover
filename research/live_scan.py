"""Private raw-price observation scan; never a validated recommendation."""
import os,re,json,urllib.request
from datetime import datetime,timezone,timedelta,date
from pathlib import Path
from collections import Counter
from .ingest import decode_snapshot
from .weekly import scan,week_end
from .sector_proxy import analyze
from .price_audit import audit

def query(sql,params=()):
    account=os.environ.get("CF_ACCOUNT_ID","")
    token=os.environ.get("CF_D1_READ_TOKEN","")
    if not re.fullmatch("[a-fA-F0-9]{32}",account) or not token:
        raise ValueError("missing credentials")
    url=f"https://api.cloudflare.com/client/v4/accounts/{account}/d1/database/24d9dd97-0cd4-4bd2-a60e-95646f8fe25a/query"
    req=urllib.request.Request(url,data=json.dumps(dict(sql=sql,params=list(params))).encode(),headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=45) as res: data=json.load(res)
    if not data.get("success") or not all(x.get("success") for x in data["result"]): raise ValueError("query failed")
    return data["result"][0]["results"]

def load_recent(weeks=30):
    """Recent paired-market raw rows from D1: (rows, calendar, names, asof, counts, quality)."""
    today=(datetime.now(timezone.utc)+timedelta(hours=9)).date()
    start=today-timedelta(weeks=weeks)
    manifest=query("""SELECT market,trade_date,row_count,1 packed FROM packed_daily WHERE trade_date>=?
    UNION ALL SELECT market,trade_date,row_count,0 packed FROM raw_daily WHERE trade_date>=?
    ORDER BY trade_date,market""",(start.strftime("%Y%m%d"),)*2)
    keys=[(x["market"],x["trade_date"]) for x in manifest]
    if len(keys)!=len(set(keys)): raise ValueError("duplicate snapshots")
    counts=Counter(d for m,d in keys)
    common={d for d,n in counts.items() if n==2}
    if not common: raise ValueError("no paired market dates")
    asof=datetime.strptime(max(common),"%Y%m%d").date()
    calendar=[datetime.strptime(d,"%Y%m%d").date() for d in sorted(common)]
    rows=[]; quality=Counter(); names={}
    # Hex avoids ambiguous REST BLOB serialization; small batches bound response size.
    for offset in range(0,len(manifest),8):
        for packed in (0,1):
            batch=[x for x in manifest[offset:offset+8] if x["packed"]==packed and x["trade_date"] in common]
            if not batch: continue
            table="packed_daily" if packed else "raw_daily"
            field="hex(payload)" if packed else "payload"
            where=" OR ".join("(market=? AND trade_date=?)" for x in batch)
            params=[v for x in batch for v in (x["market"],x["trade_date"])]
            snapshots=query(f"SELECT market,trade_date,row_count,{field} AS payload FROM {table} WHERE "+where,params)
            if {(x["market"],x["trade_date"],x["row_count"]) for x in snapshots}!={(x["market"],x["trade_date"],x["row_count"]) for x in batch}: raise ValueError("snapshot changed")
            for x in snapshots:
                payload=bytes.fromhex(x["payload"]) if packed else x["payload"]
                for row in decode_snapshot(x["market"],x["trade_date"],payload,x["row_count"],bool(packed)):
                    quality[row["quality"]]+=1
                    if row["quality"]=="ok_raw":
                        row["code"]=row["market"]+":"+row["code"]
                        names[row["code"]]=row["name"]
                        rows.append(row)
    return rows,calendar,names,asof,counts,quality

def main():
    rows,calendar,names,asof,counts,quality=load_recent()
    candidates=[]
    for medium in (20,21):
        for s in scan(rows,calendar,asof,medium):
            if s["base_reversal"]:
                candidates.append(dict(**s,name=names.get(s["code"])))
    report=dict(status="provisional_raw_observations",checked_at_utc=datetime.now(timezone.utc).isoformat(),latest_paired_date=str(asof),latest_completed_week=str(week_end(asof if asof.weekday()>=4 else asof-timedelta(days=7))),observed_paired_sessions=len(calendar),unpaired_dates=sorted(set(counts)-common),quality=dict(quality),calendar_verified=False,adjusted_prices_verified=False,sector_verified=False,earnings_verified=False,recommendations=[],candidate_count=len(candidates),candidates=sorted(candidates,key=lambda s:(s["code"],s["medium"])),warning="Raw prices and observed calendar only; missing sessions and corporate actions may invalidate all candidates. No recommendation or performance claim.")
    checks=audit(rows,calendar)
    report["price_audit"]={k:v for k,v in checks.items() if k!="findings"}
    for candidate in report["candidates"]:
        candidate["price_audit_flags"]=checks["findings"].get(candidate["code"],[])
    m=Path("research/status/industry_mapping.json")
    report["industry_proxy"]=analyze(rows,calendar,asof,json.loads(m.read_text()) if m.exists() else {})
    p=Path("research/status/candidates.json")
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str)+"\n")

if __name__=="__main__":
    try: main()
    except Exception as e: raise SystemExit("Scan failed: "+type(e).__name__) from None
