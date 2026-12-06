"""Bounded receipt-specific XBRL discovery pilot; never marks financial facts verified."""
import os,json,io,zipfile,hashlib,re,urllib.request,urllib.parse
from pathlib import Path
from datetime import datetime,timezone
import xml.etree.ElementTree as ET

def main():
    p=Path("research/status/recent_pilot" if os.environ.get("W21_RECENT_PILOT")=="1" else "research/status")
    inv=json.loads((p/"historical_filings.json").read_text())
    dest=p/"historical_xbrl_pilot.json"
    old=json.loads(dest.read_text()) if dest.exists() else {"receipts":{}}
    results=old["receipts"]
    key=os.environ["DART_API_KEY"]
    eligible=[]
    for x in inv["receipts"].values():
        match=re.search(r"(사업보고서|반기보고서|분기보고서)\s*\((\d{4})\.(\d{2})\)",x["report_nm"])
        if not match:continue
        kind,year,month=match.groups()
        # Recent exploratory pilot prioritizes relevant fiscal periods, not merely recent receipt dates.
        # Preserve the complete inventory and all previously extracted evidence.
        if os.environ.get("W21_RECENT_PILOT")=="1" and int(year)<2024:continue
        report={"사업보고서":"11011","반기보고서":"11012"}.get(kind)
        if kind=="분기보고서":report={"03":"11013","09":"11014"}.get(month)
        if not report:continue
        eligible.append((x,report))
    def priority(a):
        x,_=a
        if os.environ.get("W21_RECENT_PILOT")!="1":return (x["rcept_dt"],x["rcept_no"])
        kind,year,month=re.search(r"(사업보고서|반기보고서|분기보고서)\s*\((\d{4})\.(\d{2})\)",x["report_nm"]).groups()
        standard=(kind,month) in (("사업보고서","12"),("반기보고서","06"),("분기보고서","03"),("분기보고서","09"))
        # Prefer directly usable standalone quarters before annual cumulative statements.
        return (not standard,kind=="사업보고서",x["rcept_dt"],x["rcept_no"])
    eligible.sort(key=priority)
    batch = max(1, min(50, int(os.environ.get("W21_XBRL_BATCH", "10"))))
    def retryable(item):
        return (item.get("status") in ("unresolved_TimeoutError", "unresolved_URLError", "unresolved_HTTPError")
                or item.get("api_status") in ("020", "800", "900")) and item.get("attempts", 1) < 3
    pending = [(x,r) for x,r in eligible if x["rcept_no"] not in results]
    pending += [(x,r) for x,r in eligible if retryable(results.get(x["rcept_no"], {}))]
    for x,report in pending[:batch]:
        receipt=x["rcept_no"]
        item=dict(receipt=receipt,corp_code=x["corp_code"],stock_code=x["stock_code"],received=x["rcept_dt"],report_name=x["report_nm"],report_code=report,verified=False,historical_eligible=False)
        try:
            params=urllib.parse.urlencode(dict(crtfc_key=key,rcept_no=receipt,reprt_code=report))
            with urllib.request.urlopen("https://opendart.fss.or.kr/api/fnlttXbrl.xml?"+params,timeout=30) as response:
                blob=response.read(12_000_001)
            if len(blob)>12_000_000:raise ValueError("size_limit")
            if not zipfile.is_zipfile(io.BytesIO(blob)):
                root=ET.fromstring(blob)
                item.update(status="api_no_archive",api_status=root.findtext("status"))
            else:
                facts=[]; members=[]
                with zipfile.ZipFile(io.BytesIO(blob)) as z:
                    if sum(a.file_size for a in z.infolist())>80_000_000:raise ValueError("expanded_size_limit")
                    for a in z.infolist():
                        if not a.filename.lower().endswith((".xbrl",".xml")):continue
                        raw=z.read(a)
                        root=ET.fromstring(raw)
                        if root.tag!="{http://www.xbrl.org/2003/instance}xbrl":continue
                        members.append(dict(name=a.filename,sha256=hashlib.sha256(raw).hexdigest()))
                        contexts={v.get("id"):ET.tostring(v,encoding="unicode") for v in root.findall("{http://www.xbrl.org/2003/instance}context")}
                        units={v.get("id"):ET.tostring(v,encoding="unicode") for v in root.findall("{http://www.xbrl.org/2003/instance}unit")}
                        for v in root:
                            if v.tag.rsplit("}",1)[-1] not in ("Revenue","OperatingIncomeLoss","ProfitLossFromOperatingActivities"):continue
                            if v.get("contextRef") not in contexts or v.get("unitRef") not in units:continue
                            if len(facts)>=1000:raise ValueError("fact_limit")
                            facts.append(dict(member=a.filename,tag=v.tag,value=v.text,decimals=v.get("decimals"),context=contexts[v.get("contextRef")],unit=units[v.get("unitRef")]))
                item.update(status="candidate_facts_extracted" if facts else "no_supported_facts",archive_sha256=hashlib.sha256(blob).hexdigest(),members=members,facts=facts)
        except Exception as e:item.update(status="unresolved_"+type(e).__name__)
        item["attempts"] = results.get(receipt, {}).get("attempts", 0 if receipt not in results else 1) + 1
        results[receipt]=item
        if item.get("api_status") in ("010", "011", "012", "020", "901"):break
    old.update(checked_at_utc=datetime.now(timezone.utc).isoformat(),eligible_count=len(eligible),attempted_count=len(results),warning="Candidate XBRL facts only; archive bytes not retained, hashes permit later reconciliation. Entity, period, units, consolidation scope, restatement and first usable trading date require review. No historical financial signal or backtest allowed.")
    dest.write_text(json.dumps(old,ensure_ascii=False,separators=(",",":"))+"\n")
if __name__=="__main__":main()
