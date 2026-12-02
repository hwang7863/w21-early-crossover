"""Compare observed snapshots against separately sourced KRX calendar evidence.
Never infer a holiday from an empty stock API response.
"""
import json
from pathlib import Path
from datetime import date,datetime,timezone,timedelta
from .live_scan import query

def classify(day,markets,evidence):
    if evidence=="session":
        return "complete" if markets=={"KOSPI","KOSDAQ"} else "missing_market" if markets else "missing_both"
    if evidence=="closed":
        return "conflicting_snapshot" if markets else "official_closed"
    return "observed_unverified" if markets=={"KOSPI","KOSDAQ"} else "unknown_partial" if markets else "unknown_no_snapshot"

def main():
    p=Path("research/status")
    rows=query("""SELECT market,trade_date FROM packed_daily UNION ALL SELECT market,trade_date FROM raw_daily""")
    observed={}
    for x in rows:
        d=datetime.strptime(x["trade_date"],"%Y%m%d").date()
        if x["market"] not in ("KOSPI","KOSDAQ") or x["market"] in observed.setdefault(d,set()):raise ValueError("invalid or duplicate snapshot")
        observed[d].add(x["market"])
    # Evidence file is intentionally absent until official dates are acquired and reviewed.
    source=Path("research/evidence/krx_calendar.json")
    evidence={}
    if source.exists():
        for x in json.loads(source.read_text())["dates"]:
            d=date.fromisoformat(x["date"])
            if d in evidence or x["status"] not in ("session","closed") or not x.get("source_url") or not x.get("reviewed"):raise ValueError("invalid evidence")
            evidence[d]=x["status"]
    today=(datetime.now(timezone.utc)+timedelta(hours=9)).date()
    start=date(2021,6,1)
    end=min(today,date(2026,11,30))
    details=[]
    while start<=end:
        m=observed.get(start,set())
        details.append(dict(date=str(start),markets=sorted(m),evidence=evidence.get(start),status=classify(start,m,evidence.get(start))))
        start+=timedelta(days=1)
    from collections import Counter
    result=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="calendar_verified" if details and all(x["status"] in ("complete","official_closed") for x in details) else "incomplete_or_unverified",counts=dict(Counter(x["status"] for x in details)),official_evidence_days=sum(x["evidence"] is not None for x in details),dates=details,source="https://open.krx.co.kr/contents/MKD/01/0110/01100305/MKD01100305.jsp")
    (p/"calendar_audit.json").write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__":main()
