"""Receipt-level candidate checks and bounded document fallback.
No HTML/XML table amount is inferred without explicit review.
"""
import os,json,io,zipfile,hashlib,re,urllib.request,urllib.parse,calendar
from pathlib import Path
from datetime import date,datetime,timezone
from decimal import Decimal,InvalidOperation
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from collections import Counter

NS={"i":"http://www.xbrl.org/2003/instance","d":"http://xbrl.org/2006/xbrldi"}
def normalize(item,scope="CFS", *, prior_year=False):
    if scope not in ("CFS","OFS"):raise ValueError("statement scope")
    member="ConsolidatedMember" if scope=="CFS" else "SeparateMember"
    match=re.search(r"(분기보고서|반기보고서|사업보고서)\s*\((\d{4})\.(\d{2})\)",item["report_name"])
    if not match:return dict(status="unknown_period")
    kind,y,m=match.groups();y,m=int(y),int(m)
    if (kind,m) not in (("분기보고서",3),("반기보고서",6),("분기보고서",9),("사업보고서",12)):
        return dict(status="nonstandard_period_review")
    if prior_year:
        y-=1
    begin=date(y,m-2,1).isoformat()
    end=date(y,m,calendar.monthrange(y,m)[1]).isoformat()
    candidates={"operating_profit":set(),"revenue":set()}
    for f in item.get("facts",[]):
        try:
            c=ET.fromstring(f["context"]);u=ET.fromstring(f["unit"])
            if c.findtext("i:entity/i:identifier",namespaces=NS)!=item["corp_code"]:continue
            if c.findtext("i:period/i:startDate",namespaces=NS)!=begin or c.findtext("i:period/i:endDate",namespaces=NS)!=end:continue
            dims=c.findall(".//d:explicitMember",NS)
            if len(dims)!=1 or dims[0].get("dimension","").split(":")[-1]!="ConsolidatedAndSeparateFinancialStatementsAxis" or (dims[0].text or "").split(":")[-1]!=member:continue
            # DART may place the single statement-scope dimension in entity/segment.
            # Reject additional dimensions and any non-dimensional segment/scenario content.
            if c.findall(".//d:typedMember",NS):continue
            containers=c.findall(".//i:segment",NS)+c.findall(".//i:scenario",NS)
            if len(containers)!=1 or list(containers[0])!=dims:continue
            measures=u.findall("i:measure",NS)
            if len(measures)!=1 or measures[0].text!="iso4217:KRW" or len(u)!=1:continue
            name=f["tag"].rsplit("}",1)[-1]
            k="revenue" if name=="Revenue" else "operating_profit" if name in ("OperatingIncomeLoss","ProfitLossFromOperatingActivities") else None
            if not k:continue
            v=Decimal(f["value"])
            if v.is_finite() and v==v.to_integral_value():candidates[k].add(int(v))
        except (ValueError,TypeError,KeyError,ET.ParseError,InvalidOperation):continue
    return dict(status="candidate_quarter_pair" if all(len(v)==1 for v in candidates.values()) else "missing_or_conflicting_quarter_facts",period_start=begin,period_end=end,scope=scope,currency="KRW",values={k:next(iter(v)) if len(v)==1 else None for k,v in candidates.items()},counts={k:len(v) for k,v in candidates.items()},verified=False,historical_eligible=False)

def comparative_quarters(receipts, checks, scope):
    """Find same-receipt comparative facts, available as of that receipt only."""
    comparisons = {}
    for receipt, current in checks.items():
        if current["status"] != "candidate_quarter_pair":
            continue
        item = receipts[receipt]
        previous = normalize(item, scope, prior_year=True)
        comparisons[receipt] = {
            "status": (
                "candidate_same_receipt_yoy"
                if previous["status"] == "candidate_quarter_pair"
                else "missing_or_conflicting_prior_year_facts"
            ),
            "corp_code": item["corp_code"],
            "received": item["received"],
            "report_name": item["report_name"],
            "current": current,
            "previous": previous,
            "verified": False,
            "historical_eligible": False,
        }
    return comparisons


class TableReader(HTMLParser):
    """Tolerant row reader for DART XML-like documents; no numeric interpretation."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags=Counter();self.rows=[];self.row=None;self.cell=None
    def handle_starttag(self,tag,attrs):
        tag=tag.split(":")[-1].lower()
        self.tags[tag]+=1
        if tag=="tr":
            self.finish_row()
            self.row=[]
        elif tag in ("td","th","te","tu") and self.row is not None:
            self.finish_cell()
            self.cell=[]
    def handle_data(self,data):
        if self.cell is not None:self.cell.append(data)
    def finish_cell(self):
        if self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
        self.cell=None
    def finish_row(self):
        self.finish_cell()
        if self.row:
            if any(re.search(r"영업\s*이익|영업\s*손실|매출\s*액|영업\s*수익",v) for v in self.row):
                if len(self.rows)<50:self.rows.append([v[:500] for v in self.row][:20])
        self.row=None
    def handle_endtag(self,tag):
        tag=tag.split(":")[-1].lower()
        if tag in ("td","th","te","tu"):self.finish_cell()
        elif tag=="tr":self.finish_row()

def document_rows(raw):
    declared=re.search(br'encoding\s*=\s*["\']([^"\']+)["\']',raw[:200],re.I)
    encodings=[declared.group(1).decode("ascii","ignore")] if declared else []
    encodings+=["utf-8-sig","cp949","euc-kr"]
    for encoding in encodings:
        try:decoded=raw.decode(encoding);break
        except (UnicodeError,LookupError):continue
    else:return [],dict(status="decode_failed")
    parser=TableReader()
    parser.feed(decoded);parser.close();parser.finish_row()
    return parser.rows,dict(status="parsed",encoding=encoding,tag_counts=dict(parser.tags.most_common(20)),row_tags=parser.tags["tr"],cell_tags=sum(parser.tags[t] for t in ("td","th","te","tu")))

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
                rows,diagnostic=document_rows(raw)
                members.append(dict(name=a.filename,sha256=hashlib.sha256(raw).hexdigest(),diagnostic=diagnostic))
                for cells in rows:
                    if len(matches)<50:matches.append(dict(member=a.filename,cells=cells))
        return dict(status="document_rows_for_review" if matches else "document_no_matching_rows",archive_sha256=hashlib.sha256(blob).hexdigest(),members=members,rows=matches,parser_version=2)
    except Exception as e:return dict(status="unresolved_"+type(e).__name__)

def main():
    p=Path("research/status/recent_pilot" if os.environ.get("W21_RECENT_PILOT")=="1" else "research/status");src=json.loads((p/"historical_xbrl_pilot.json").read_text())
    out=p/"historical_fact_review.json"
    old=json.loads(out.read_text()) if out.exists() else {}
    docs=old.get("fallback",{})
    checks={k:normalize(v) for k,v in src["receipts"].items() if v.get("facts")}
    separate_checks={k:normalize(v,"OFS") for k,v in src["receipts"].items() if v.get("facts")}
    missing=[k for k,v in src["receipts"].items() if not v.get("facts") and (k not in docs or (docs[k].get("status")=="document_no_matching_rows" and docs[k].get("parser_version",1)<2))]
    for k in sorted(missing)[:10]:docs[k]=fallback(k,os.environ["DART_API_KEY"])
    from collections import Counter
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),source_pilot=src["checked_at_utc"],checks=checks,separate_checks=separate_checks,separate_check_counts=dict(Counter(x["status"] for x in separate_checks.values())),fallback=docs,check_counts=dict(Counter(x["status"] for x in checks.values())),fallback_counts=dict(Counter(x["status"] for x in docs.values())),verified=False,historical_eligible=False,warning="Quarter candidates only. Table snippets omit full headers and are never interpreted as verified numbers. Original receipts, taxonomy namespaces, statement scope, adjustments, fiscal calendar and availability require review.")
    if os.environ.get("W21_RECENT_PILOT") == "1":
        report["comparative_checks"] = {
            scope: comparative_quarters(src["receipts"], scope_checks, scope)
            for scope, scope_checks in (("CFS", checks), ("OFS", separate_checks))
        }
        report["comparative_check_counts"] = {
            scope: dict(Counter(row["status"] for row in scope_checks.values()))
            for scope, scope_checks in report["comparative_checks"].items()
        }
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
