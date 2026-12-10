"""Current DART evidence discovery only; never historical verification."""
import os,io,zipfile,json,urllib.request,urllib.parse,xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime,timezone,date,timedelta
from .dart_client import filings,current_statement,Budget

def corporations(key):
    url="https://opendart.fss.or.kr/api/corpCode.xml?"+urllib.parse.urlencode({"crtfc_key":key})
    with urllib.request.urlopen(url,timeout=40) as res: blob=res.read(30_000_001)
    if len(blob)>30_000_000: raise ValueError("corporation archive too large")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        members=[x for x in z.infolist() if x.filename.lower().endswith(".xml")]
        if len(members)!=1 or members[0].file_size>100_000_000: raise ValueError("unexpected archive")
        root=ET.fromstring(z.read(members[0]))
    out={}
    for x in root.findall("list"):
        stock=(x.findtext("stock_code") or "").strip()
        corp=(x.findtext("corp_code") or "").strip()
        if len(stock)==6 and len(corp)==8 and corp.isdigit():
            if stock in out and out[stock]!=corp: raise ValueError("ambiguous stock mapping")
            out[stock]=corp
    return out

def main():
    p=Path("research/status/candidates.json")
    report=json.loads(p.read_text())
    key=os.environ.get("DART_API_KEY")
    now=datetime.now(timezone.utc)
    today=(now+timedelta(hours=9)).date()
    output=dict(checked_at_utc=now.isoformat(),source_scan=report["checked_at_utc"],verified=False,historical_eligible=False,companies=[])
    if not key:
        output["status"]="missing_dart_secret"
    else:
        mapping=corporations(key)
        output["status"]="discovery_only"
        budget=Budget("W21_DART_DISCOVERY_SECONDS",300)
        codes=sorted({x["code"] for x in report["candidates"]})
        for n,code in enumerate(codes,1):
            stock=code.split(":")[-1]
            corp=mapping.get(stock)
            item=dict(code=code,corp_code=corp,verified=False,turnaround_qoq=None,turnaround_yoy=None)
            budget.progress("financial_discovery",n,len(codes))
            if corp and budget.exhausted():item["status"]="not_queried_time_budget"
            elif corp:
                try:
                    docs=filings(corp,today-timedelta(days=150),today,key=key)
                    item["filings"]=[{k:x.get(k) for k in ("rcept_no","rcept_dt","report_nm")} for x in docs]
                    item["status"]="filings_discovered_not_verified"
                except Exception as e:
                    item["status"]="request_failed_"+type(e).__name__
            else: item["status"]="mapping_missing"
            output["companies"].append(item)
    Path("research/status/financial_discovery.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":
    try: main()
    except Exception as e: raise SystemExit("DART discovery failed: "+type(e).__name__) from None
