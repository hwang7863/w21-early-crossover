"""Read-only D1 status bridge. Stdlib only; no secrets or raw rows in output."""
import os,json,urllib.request,re
from datetime import datetime,timezone,timedelta
from pathlib import Path
# Saved snapshots can coexist with older empty-response records.
MISSING_REVIEW = """NOT EXISTS (
    SELECT 1 FROM raw_daily p WHERE p.market=r.market AND p.trade_date=r.trade_date
) AND NOT EXISTS (
    SELECT 1 FROM packed_daily p WHERE p.market=r.market AND p.trade_date=r.trade_date
)"""
SQL=f"""WITH s AS (
SELECT market,trade_date,row_count,length(CAST(payload AS BLOB)) bytes FROM raw_daily
UNION ALL SELECT market,trade_date,row_count,byte_count FROM packed_daily
) SELECT market,COUNT(*) snapshots,COUNT(DISTINCT trade_date) days,
SUM(row_count) records,SUM(bytes) payload_bytes,MIN(trade_date) oldest,MAX(trade_date) newest,
(SELECT next_date FROM backfill_cursor c WHERE c.market=s.market) next_date,
(SELECT COUNT(*) FROM review_dates r WHERE r.market=s.market AND {MISSING_REVIEW}) review_days
FROM s GROUP BY market"""
def main():
    account=os.environ.get("CF_ACCOUNT_ID","")
    token=os.environ.get("CF_D1_READ_TOKEN","")
    if not re.fullmatch("[a-fA-F0-9]{32}",account) or not token:
        raise SystemExit("Missing read-only D1 credentials")
    url=f"https://api.cloudflare.com/client/v4/accounts/{account}/d1/database/24d9dd97-0cd4-4bd2-a60e-95646f8fe25a/query"
    req=urllib.request.Request(url,data=json.dumps({"sql":SQL}).encode(),headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=30) as res: data=json.load(res)
        if not data.get("success") or not all(x.get("success") for x in data["result"]): raise ValueError()
        rows=data["result"][0]["results"]
        allowed={"market","snapshots","days","records","payload_bytes","oldest","newest","next_date","review_days"}
        if any(set(x)!=allowed or x["market"] not in ("KOSPI","KOSDAQ") for x in rows): raise ValueError()
        report={"checked_at_utc":datetime.now(timezone.utc).isoformat(),"markets":rows,"status":"query_succeeded","payload_limit_bytes":340000000,"database_allocated_bytes":data["result"][0].get("meta",{}).get("size_after")}
    except Exception:
        raise SystemExit("D1 query failed; previous report retained")
    def extra(sql,params=()):
        request=urllib.request.Request(url,data=json.dumps({"sql":sql,"params":list(params)}).encode(),headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"},method="POST")
        with urllib.request.urlopen(request,timeout=30) as res: result=json.load(res)
        if not result.get("success") or not all(x.get("success") for x in result["result"]): raise ValueError("query failed")
        return result["result"][0]["results"]
    try:
        today=(datetime.now(timezone.utc)+timedelta(hours=9)).date()
        cutoff=(today-timedelta(days=14)).strftime("%Y%m%d")
        report["recent_snapshots"]=extra("SELECT market,trade_date,row_count FROM packed_daily WHERE trade_date>=? UNION ALL SELECT market,trade_date,row_count FROM raw_daily WHERE trade_date>=? ORDER BY trade_date,market",(cutoff,cutoff))
        report["recent_review_dates"]=extra(f"SELECT market,trade_date,reason FROM review_dates r WHERE trade_date>=? AND {MISSING_REVIEW} ORDER BY trade_date,market",(cutoff,))
        tables=extra("SELECT name FROM sqlite_master WHERE type=\'table\' AND name=\'recent_collection_status\'")
        report["recent_attempts"]=extra("SELECT market,trade_date,checked_at,status,http,row_count FROM recent_collection_status WHERE trade_date>=? ORDER BY trade_date,market",(cutoff,)) if tables else []
        report["diagnostic_status"]="available" if tables else "awaiting_worker_schema"
        backfill=extra("SELECT name FROM sqlite_master WHERE type=\'table\' AND name=\'backfill_status\'")
        report["backfill_last_attempt"]=extra("SELECT market,trade_date,checked_at,status,http,row_count FROM backfill_status ORDER BY market") if backfill else []
        compaction=extra("SELECT name FROM sqlite_master WHERE type=\'table\' AND name=\'compaction_log\'")
        report["compaction"]=extra("SELECT status,COUNT(*) snapshots,SUM(before_bytes) before_bytes,SUM(after_bytes) after_bytes,MAX(checked_at) last_checked FROM compaction_log GROUP BY status") if compaction else "not_started"
    except Exception:
        report["diagnostic_status"]="query_failed"
    p=Path("research/status/latest.json");p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__": main()
