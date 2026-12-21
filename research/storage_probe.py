"""Read-only probe: how much smaller old D1 snapshots get with a lossless column layout.
Writes only aggregate byte counts; no payload content, no credentials."""
import json,gzip,zlib,sys
from pathlib import Path
from datetime import datetime,timezone
from .live_scan import query

def to_columns(rows):
    """Lossless: same keys in same order for every row -> {"k":keys,"c":columns}; else None."""
    if not rows: return None
    keys=list(rows[0].keys())
    if any(list(r.keys())!=keys for r in rows): return None
    return {"v":1,"k":keys,"c":[[r[k] for r in rows] for k in keys]}

def from_columns(obj):
    keys,cols=obj["k"],obj["c"]
    return [dict(zip(keys,vals)) for vals in zip(*cols)]

def sizes(rows):
    raw=json.dumps(rows,ensure_ascii=False,separators=(",",":")).encode()
    out={"json_gzip6":len(gzip.compress(raw,6)),"json_gzip9":len(gzip.compress(raw,9))}
    col=to_columns(rows)
    if col is not None:
        assert from_columns(col)==rows
        cj=json.dumps(col,ensure_ascii=False,separators=(",",":")).encode()
        out["col_gzip9"]=len(gzip.compress(cj,9))
    return out

def main():
    split=query("""SELECT 'raw' t,COUNT(*) n,COALESCE(SUM(length(CAST(payload AS BLOB))),0) b FROM raw_daily
    UNION ALL SELECT 'packed',COUNT(*),COALESCE(SUM(byte_count),0) FROM packed_daily""")
    years=query("SELECT substr(trade_date,1,4) y,COUNT(*) n,SUM(byte_count) b FROM packed_daily GROUP BY y ORDER BY y")
    days=query("SELECT market,trade_date,row_count,byte_count FROM packed_daily WHERE substr(trade_date,5,4) IN ('0315','0915') ORDER BY trade_date,market")
    sample=[]; tot={"stored":0}
    for d in days[:24]:
        x=query("SELECT hex(payload) p FROM packed_daily WHERE market=? AND trade_date=?",(d["market"],d["trade_date"]))[0]
        stored=bytes.fromhex(x["p"]); rows=json.loads(gzip.decompress(stored))
        s=sizes(rows); s["stored"]=len(stored)
        for k,v in s.items(): tot[k]=tot.get(k,0)+v
        sample.append({"market":d["market"],"trade_date":d["trade_date"],**s})
    report={"checked_at_utc":datetime.now(timezone.utc).isoformat(),"source":"D1 w21-market-data (read-only)",
            "tables":split,"packed_by_year":years,"sample_count":len(sample),"sample_totals":tot,
            "ratio_vs_stored":{k:round(v/tot["stored"],3) for k,v in tot.items()} if tot["stored"] else {},
            "sample":sample}
    Path("research/status/storage_probe.json").write_text(json.dumps(report,ensure_ascii=False,indent=1))
    print(json.dumps({k:report[k] for k in ("tables","sample_count","ratio_vs_stored")},ensure_ascii=False))

if __name__=="__main__": main()
