"""Collect current industry classifications, never backdate them."""
import os,json,re,urllib.request,urllib.parse
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
from .financial_discovery import corporations
from .live_scan import query
from .ingest import decode_snapshot

def main():
    key=os.environ["DART_API_KEY"]
    mapping=corporations(key)
    manifest=query("""SELECT market,trade_date,row_count,1 packed FROM packed_daily
    UNION ALL SELECT market,trade_date,row_count,0 packed FROM raw_daily ORDER BY trade_date DESC""")
    dates={}
    for x in manifest: dates.setdefault(x["trade_date"],[]).append(x)
    day=next(d for d,a in dates.items() if len(a)==2 and {x["market"] for x in a}=={"KOSPI","KOSDAQ"})
    universe={}
    for x in dates[day]:
        packed=x["packed"]
        table="packed_daily" if packed else "raw_daily"
        field="hex(payload)" if packed else "payload"
        a=query(f"SELECT row_count,{field} payload FROM {table} WHERE market=? AND trade_date=?",(x["market"],day))[0]
        for row in decode_snapshot(x["market"],day,bytes.fromhex(a["payload"]) if packed else a["payload"],a["row_count"],bool(packed)):
            universe[row["market"]+":"+row["code"]]=mapping.get(row["code"])
    folder=Path("research/status")
    path=folder/"industry_mapping.json"
    old=json.loads(path.read_text()) if path.exists() else {}
    cache=old.get("companies",{})
    now=datetime.now(timezone.utc).isoformat()
    def get(corp):
        try:
            url="https://opendart.fss.or.kr/api/company.json?"+urllib.parse.urlencode(dict(crtfc_key=key,corp_code=corp))
            with urllib.request.urlopen(url,timeout=20) as res: d=json.load(res)
            code=str(d.get("induty_code","")).strip()
            if d.get("status")!="000" or d.get("corp_code")!=corp or not re.fullmatch(r"[0-9]{2,6}",code):return corp,None
            return corp,dict(industry_code=code,observed_at=now,stock_code=d.get("stock_code"))
        except Exception:return corp,None
    attempts=old.get("attempts",{})
    needed=sorted({v for v in universe.values() if v and v not in cache and attempts.get(v,0)<3},key=lambda v:(attempts.get(v,0),v))
    # Bound each manual execution; continue from the saved cache.
    with ThreadPoolExecutor(max_workers=3) as pool:
        for corp,item in pool.map(get,needed[:150]):
            attempts[corp]=attempts.get(corp,0)+1
            if item:cache[corp]=item
    mapped={stock:cache[corp] for stock,corp in universe.items() if corp in cache and cache[corp].get("stock_code")==stock.split(":")[-1]}
    report=dict(observed_at=now,universe_date=day,universe_count=len(universe),mapped_count=len(mapped),remaining_unqueried=len([v for v in set(universe.values()) if v and v not in cache]),retryable_count=sum(1 for v in set(universe.values()) if v and v not in cache and attempts.get(v,0)<3),exhausted_count=sum(1 for v in set(universe.values()) if v and v not in cache and attempts.get(v,0)>=3),attempts=attempts,companies=cache,membership=mapped,historical_eligible=False,source="OpenDART company.json",warning="Current industry codes only, not historical membership or news themes. Missing mappings are unknown.")
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":
    try:main()
    except Exception as e:raise SystemExit("Industry discovery failed: "+type(e).__name__) from None
