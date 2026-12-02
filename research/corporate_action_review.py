"""Discover corporate-action notices for current flagged candidates.
Notice titles are evidence pointers, not effective dates or adjustment factors.
"""
import json,os,re,urllib.request,urllib.parse
from pathlib import Path
from datetime import date,datetime,timedelta,timezone

PATTERN=re.compile(r"주식분할|주식병합|액면분할|액면병합|감자|합병|회사분할|무상증자|유상증자|주식배당|권리락")
def main():
    p=Path("research/status")
    scan=json.loads((p/"candidates.json").read_text())
    discovery=json.loads((p/"financial_discovery.json").read_text())
    if discovery["source_scan"]!=scan["checked_at_utc"]:raise ValueError("stale company mapping")
    mapping={x["code"]:x.get("corp_code") for x in discovery["companies"]}
    codes=sorted({x["code"] for x in scan["candidates"] if x.get("price_audit_flags")})
    end=date.fromisoformat(scan["latest_paired_date"])
    begin=end-timedelta(weeks=30)
    results=[]
    for code in codes[:15]:
        corp=mapping.get(code)
        item=dict(code=code,corp_code=corp,notices=[],status="mapping_missing",adjustment_verified=False)
        if corp:
            try:
                for page in range(1,4):
                    params=urllib.parse.urlencode(dict(crtfc_key=os.environ["DART_API_KEY"],corp_code=corp,bgn_de=begin.strftime("%Y%m%d"),end_de=end.strftime("%Y%m%d"),last_reprt_at="N",page_no=page,page_count=100))
                    with urllib.request.urlopen("https://opendart.fss.or.kr/api/list.json?"+params,timeout=12) as res:d=json.load(res)
                    if d.get("status")=="013":
                        item["status"]="no_results";break
                    if d.get("status")!="000":
                        item["status"]="api_error";break
                    for x in d.get("list",[]):
                        if x.get("corp_code")==corp and PATTERN.search(x.get("report_nm","")):
                            item["notices"].append({k:x.get(k) for k in ("rcept_no","rcept_dt","report_nm")})
                    if page>=int(d["total_page"]):
                        item["status"]="notice_search_complete";break
                else:item["status"]="page_limit"
            except Exception:item["status"]="request_or_parse_failed"
        results.append(item)
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),source_scan=scan["checked_at_utc"],flagged_candidates=len(codes),queried_candidates=len(results),remaining=max(0,len(codes)-15),results=results,adjusted_prices_verified=False,warning="Title search only; notices may be irrelevant, incomplete or earlier than the scan window. No effective dates, adjustment ratios or verified prices inferred.")
    (p/"corporate_action_review.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
