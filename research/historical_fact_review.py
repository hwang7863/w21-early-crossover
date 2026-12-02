"""Receipt-level candidate checks and bounded document fallback.
No HTML/XML table amount is inferred without explicit review.
"""
import os,json,io,zipfile,hashlib,re,urllib.request,urllib.parse,calendar
from pathlib import Path
from datetime import date,datetime,timezone
from decimal import Decimal,InvalidOperation
import xml.etree.ElementTree as ET

NS={"i":"http://www.xbrl.org/2003/instance","d":"http://xbrl.org/2006/xbrldi"}
def normalize(item):
    match=re.search(r"(분기보고서|반기보고서|사업보고서)\s*\((\d{4})\.(\d{2})\)",item["report_name"])
    if not match:return dict(status="unknown_period")
    kind,y,m=match.groups();y,m=int(y),int(m)
    if (kind,m) not in (("분기보고서",3),("반기보고서",6),("분기보고서",9),("사업보고서",12)):
        return dict(status="nonstandard_period_review")
    begin=date(y,m-2,1).isoformat()
    end=date(y,m,calendar.monthrange(y,m)[1]).isoformat()
    candidates={"operating_profit":set(),"revenue":set()}
    for f in item.get("facts",[]):
        try:
            c=ET.fromstring(f["context"]);u=ET.fromstring(f["unit"])
            if c.findtext("i:entity/i:identifier",namespaces=NS)!=item["corp_code"]:continue
            if c.findtext("i:period/i:startDate",namespaces=NS)!=begin or c.findtext("i:period/i:endDate",namespaces=NS)!=end:continue
            dims=c.findall(".//d:explicitMember",NS)
            if len(dims)!=1 or dims[0].get("dimension","").split(":")[-1]!="ConsolidatedAndSeparateFinancialStatementsAxis" or (dims[0].text or "").split(":")[-1]!="ConsolidatedMember":continue
            if c.findall(".//d:typedMember",NS) or c.findall(".//i:segment",NS):continue
            measures=u.findall("i:measure",NS)
            if len(measures)!=1 or measures[0].text!="iso4217:KRW" or len(u)!=1:continue
            name=f["tag"].rsplit("}",1)[-1]
            k="revenue" if name=="Revenue" else "operating_profit" if name in ("OperatingIncomeLoss","ProfitLossFromOperatingActivities") else None
            if not k:continue
            v=Decimal(f["value"])
            if v.is_finite() and v==v.to_integral_value():candidates[k].add(int(v))
        except (ValueError,TypeError,KeyError,ET.ParseError,InvalidOperation):continue
    return dict(status="candidate_quarter_pair" if all(len(v)==1 for v in candidates.values()) else "missing_or_conflicting_quarter_facts",period_start=begin,period_end=end,scope="CFS",currency="KRW",values={k:next(iter(v)) if len(v)==1 else None for k,v in candidates.items()},counts={k:len(v) for k,v in candidates.items()},verified=False,historical_eligible=False)

def fallback(receipt,key):
    try:
        params=urllib.parse.urlencode(dict(crtfc_key=key,rcept_no=receipt))
        with urllib.request.urlopen("https://opendart.fss.or.kr/api/document.xml?"+params,timeout=30) as res:blob=res.read(12_000_001)
        if len(blob)>12_000_000:return dict(status="size_limit")
        if not zipfile.is_zipfile(io.BytesIO(blob)):
            root=ET.fromstring(blob)
            return dict(status="api_no_archive",api_status=root.findtext("status"))
        matches=[];members=[]
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            if sum(x.file_size for x in z.infolist())>80_000_000:return dict(status="expanded_size_limit")
            for a in z.infolist():
                if not a.filename.lower().endswith(".xml"):continue
                raw=z.read(a)
                members.append(dict(name=a.filename,sha256=hashlib.sha256(raw).hexdigest()))
                try:root=ET.fromstring(raw)
                except ET.ParseError:continue
                for node in root.iter():
                    if node.tag.rsplit("}",1)[-1].upper()!="TR":continue
                    cells=[" ".join("".join(v.itertext()).split()) for v in node if v.tag.rsplit("}",1)[-1].upper() in ("TD","TH","TE")]
                    if cells and any(re.search(r"영업\s*(이익|손실)|매출\s*액",v) for v in cells):
                        if len(matches)<50:matches.append(dict(member=a.filename,cells=[v[:500] for v in cells][:20]))
        return dict(status="document_rows_for_review" if matches else "document_no_matching_rows",archive_sha256=hashlib.sha256(blob).hexdigest(),members=members,rows=matches)
    except Exception as e:return dict(status="unresolved_"+type(e).__name__)

def main():
    p=Path("research/status");src=json.loads((p/"historical_xbrl_pilot.json").read_text())
    out=p/"historical_fact_review.json"
    old=json.loads(out.read_text()) if out.exists() else {}
    docs=old.get("fallback",{})
    checks={k:normalize(v) for k,v in src["receipts"].items() if v.get("facts")}
    missing=[k for k,v in src["receipts"].items() if not v.get("facts") and k not in docs]
    for k in sorted(missing)[:10]:docs[k]=fallback(k,os.environ["DART_API_KEY"])
    from collections import Counter
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),source_pilot=src["checked_at_utc"],checks=checks,fallback=docs,check_counts=dict(Counter(x["status"] for x in checks.values())),fallback_counts=dict(Counter(x["status"] for x in docs.values())),verified=False,historical_eligible=False,warning="Quarter candidates only. Table snippets omit full headers and are never interpreted as verified numbers. Original receipts, taxonomy namespaces, statement scope, adjustments, fiscal calendar and availability require review.")
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
