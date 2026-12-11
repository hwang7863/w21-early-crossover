"""Resumable receipt-specific XBRL fact collection for point-in-time earnings research.

For each periodic report receipt in research/status/historical_filings.json, download the
receipt's own XBRL (OpenDART fnlttXbrl) and keep only compact revenue / operating profit facts:
[item, period_start, period_end, scope, value]. The receipt date is the earliest date the facts
could be known, so later restatements never leak backward. Nothing is marked verified.

Bounded by a wall-clock budget and a small thread pool; already processed receipts are skipped.
Output is sharded by receipt year under research/status/xbrl_facts/.
"""
import io,json,os,re,time,zipfile,hashlib,urllib.request,urllib.parse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone
from decimal import Decimal,InvalidOperation
from pathlib import Path
import xml.etree.ElementTree as ET

NS={"i":"http://www.xbrl.org/2003/instance","d":"http://xbrl.org/2006/xbrldi"}
ITEMS={"Revenue":"revenue","OperatingIncomeLoss":"operating_profit","ProfitLossFromOperatingActivities":"operating_profit"}
SCOPES={"ConsolidatedMember":"CFS","SeparateMember":"OFS"}
PERIOD=re.compile(r"(사업보고서|반기보고서|분기보고서)\s*\((\d{4})\.(\d{2})\)")
STANDARD={("분기보고서","03"):"11013",("반기보고서","06"):"11012",("분기보고서","09"):"11014",("사업보고서","12"):"11011"}
FOLDER=Path("research/status/xbrl_facts")

def report_code(name):
    m=PERIOD.search(name or "")
    return STANDARD.get((m.group(1),m.group(3))) if m else None

def parse_instance(raw,corp_code):
    """Compact KRW duration facts for revenue / operating profit; contexts with other dimensions are dropped."""
    root=ET.fromstring(raw)
    if root.tag!="{http://www.xbrl.org/2003/instance}xbrl":return None
    contexts={}
    for c in root.findall("i:context",NS):
        if c.findtext("i:entity/i:identifier",namespaces=NS)!=corp_code:continue
        start=c.findtext("i:period/i:startDate",namespaces=NS);end=c.findtext("i:period/i:endDate",namespaces=NS)
        if not start or not end:continue
        if c.findall(".//d:typedMember",NS):continue
        dims=c.findall(".//d:explicitMember",NS)
        if len(dims)>1:continue
        if dims:
            if dims[0].get("dimension","").split(":")[-1]!="ConsolidatedAndSeparateFinancialStatementsAxis":continue
            scope=SCOPES.get((dims[0].text or "").split(":")[-1])
            if not scope:continue
        else:scope="none"
        contexts[c.get("id")]=(start,end,scope)
    krw={u.get("id") for u in root.findall("i:unit",NS) if len(u)==1 and u.findtext("i:measure",namespaces=NS)=="iso4217:KRW"}
    facts=set()
    for v in root:
        item=ITEMS.get(v.tag.rsplit("}",1)[-1])
        if not item or v.get("contextRef") not in contexts or v.get("unitRef") not in krw:continue
        try:d=Decimal((v.text or "").strip())
        except InvalidOperation:continue
        if not d.is_finite() or d!=d.to_integral_value():continue
        start,end,scope=contexts[v.get("contextRef")]
        facts.add((item,start,end,scope,int(d)))
    return sorted(facts)

def parse_archive(blob,corp_code):
    if not zipfile.is_zipfile(io.BytesIO(blob)):
        try:status=ET.fromstring(blob).findtext("status")
        except ET.ParseError:status=None
        return dict(status="api_no_archive",api_status=status)
    facts=set();members=0
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        if sum(a.file_size for a in z.infolist())>80_000_000:return dict(status="expanded_size_limit")
        for a in z.infolist():
            if not a.filename.lower().endswith((".xbrl",".xml")):continue
            try:got=parse_instance(z.read(a),corp_code)
            except ET.ParseError:continue
            if got is None:continue
            members+=1;facts.update(got)
    if not members:return dict(status="no_instance")
    return dict(status="facts_extracted" if facts else "no_supported_facts",facts=[list(f) for f in sorted(facts)],sha256=hashlib.sha256(blob).hexdigest())

def fetch(receipt,code,key,timeout=30):
    params=urllib.parse.urlencode(dict(crtfc_key=key,rcept_no=receipt,reprt_code=code))
    with urllib.request.urlopen("https://opendart.fss.or.kr/api/fnlttXbrl.xml?"+params,timeout=timeout) as r:
        blob=r.read(12_000_001)
    if len(blob)>12_000_000:raise ValueError("size_limit")
    return blob

def load_shards(folder=FOLDER):
    done={}
    for f in sorted(folder.glob("[0-9][0-9][0-9][0-9].json")):done.update(json.loads(f.read_text()))
    return done

def save_shards(done,folder=FOLDER):
    folder.mkdir(parents=True,exist_ok=True)
    by={}
    for k,v in done.items():by.setdefault(v["received"][:4],{})[k]=v
    for year,items in by.items():
        (folder/f"{year}.json").write_text(json.dumps(dict(sorted(items.items())),ensure_ascii=False,separators=(",",":"))+"\n")

def eligible(inventory):
    out=[]
    for x in inventory["receipts"].values():
        code=report_code(x.get("report_nm"))
        if code and x.get("stock_code"):out.append((x,code))
    # Original filings before corrections, then oldest first so coverage grows evenly through time.
    out.sort(key=lambda a:(a[0]["report_nm"].startswith("["),a[0]["rcept_dt"],a[0]["rcept_no"]))
    return out

def main(fetcher=fetch):
    key=os.environ.get("DART_API_KEY")
    if not key:raise SystemExit("missing DART_API_KEY")
    budget=float(os.environ.get("W21_XBRL_SECONDS",600));workers=int(os.environ.get("W21_XBRL_WORKERS",4))
    inventory=json.loads(Path("research/status/historical_filings.json").read_text())
    done=load_shards()
    todo=[(x,c) for x,c in eligible(inventory) if x["rcept_no"] not in done]
    start=time.monotonic();attempted=0
    def work(x,code):
        item=dict(corp_code=x["corp_code"],stock_code=x["stock_code"],corp_cls=x.get("corp_cls"),received=x["rcept_dt"],report_name=x["report_nm"].strip(),report_code=code,verified=False)
        try:item.update(parse_archive(fetcher(x["rcept_no"],code,key),x["corp_code"]))
        except Exception as e:item.update(status="unresolved_"+type(e).__name__)
        return x["rcept_no"],item
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending=set();queue=iter(todo)
        def submit():
            for x,c in queue:
                pending.add(pool.submit(work,x,c));return True
            return False
        for _ in range(workers*2):submit()
        while pending:
            fut=next(as_completed(pending));pending.discard(fut)
            receipt,item=fut.result()
            # Transient network failures are retried on a later run instead of being stored.
            if not item["status"].startswith("unresolved_URLError") and not item["status"].startswith("unresolved_TimeoutError"):
                done[receipt]=item
            attempted+=1
            if attempted%50==0:print(f"xbrl {attempted} attempted, elapsed {time.monotonic()-start:.0f}s",flush=True)
            if time.monotonic()-start<budget:submit()
    save_shards(done)
    total=eligible(inventory)
    counts=Counter(v["status"] for v in done.values())
    by_year=Counter(v["received"][:4] for v in done.values() if v["status"]=="facts_extracted")
    summary=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),inventory_checked_at=inventory.get("checked_at_utc"),
        inventory_complete=inventory.get("inventory_complete",inventory.get("complete")),eligible=len(total),processed=len(done),remaining=len(total)-sum(1 for x,_ in total if x["rcept_no"] in done),
        attempted_this_run=attempted,status_counts=dict(counts),facts_by_receipt_year=dict(sorted(by_year.items())),
        verified=False,historical_eligible=False,
        warning="Receipt-specific XBRL facts as filed; the receipt date bounds availability. Fourth-quarter values must be derived (annual minus nine-month cumulative). Scope, restatements and first tradable date still require review.")
    (FOLDER/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=1)+"\n")

if __name__=="__main__":main()
