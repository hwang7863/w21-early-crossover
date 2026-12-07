"""Bounded multi-company DART discovery. Never historical evidence."""
import json, os, urllib.parse, urllib.request
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict

def main():
    root=Path("research/status")
    inventory=json.loads((root/"historical_filings.json").read_text())
    dest=root/"core_financial_discovery.json"
    old=json.loads(dest.read_text()) if dest.exists() else {"batches":{}}
    groups=defaultdict(set)
    versions={}
    import re
    for x in inventory["receipts"].values():
        m=re.search(r"(사업보고서|반기보고서|분기보고서)\s*\((\d{4})\.(\d{2})\)",x["report_nm"])
        if not m: continue
        kind,year,month=m.groups()
        report={("사업보고서","12"):"11011",("반기보고서","06"):"11012",("분기보고서","03"):"11013",("분기보고서","09"):"11014"}.get((kind,month))
        if report and 2021<=int(year)<=2026:
            c=x["corp_code"]
            groups[(year,report)].add(c)
            k=(year,report,c)
            versions[k]=max(versions.get(k,""),x["rcept_no"])
    done={tuple(v) for b in old["batches"].values() for v in b.get("complete",[]) if b.get("versions",{}).get(v[2])==versions.get(tuple(v))}
    attempts=defaultdict(int)
    for b in old["batches"].values():
        if b.get("status") not in ("000","013"): continue
        for v in b.get("requested",[]):
            if b.get("versions",{}).get(v[2])==versions.get(tuple(v)): attempts[tuple(v)]+=1
    old.pop("last_error",None)
    calls=0
    for (year,report),corps in sorted(groups.items(),reverse=True):
        pending=sorted(c for c in corps if (year,report,c) not in done and attempts[(year,report,c)]<3)
        for i in range(0,len(pending),50):
            if calls>=4: break
            chunk=pending[i:i+50]
            params=dict(crtfc_key=os.environ["DART_API_KEY"],corp_code=",".join(chunk),bsns_year=year,reprt_code=report)
            calls+=1
            try:
                with urllib.request.urlopen("https://opendart.fss.or.kr/api/fnlttMultiAcnt.json?"+urllib.parse.urlencode(params),timeout=25) as r: data=json.load(r)
            except Exception:
                old["last_error"]="request_failed"
                break
            status=data.get("status")
            rows=[]
            for x in data.get("list",[]):
                if x.get("sj_div")!="IS" or x.get("account_nm") not in ("매출액","영업이익","영업이익(손실)","수익(매출액)"): continue
                rows.append({k:x.get(k) for k in ("corp_code","stock_code","rcept_no","bsns_year","reprt_code","fs_div","account_nm","thstrm_nm","thstrm_amount","thstrm_add_amount","frmtrm_nm","frmtrm_amount","frmtrm_add_amount","currency")})
            complete=[]
            for c in chunk:
                for scope in ("CFS","OFS"):
                    valid=[x for x in rows if x["corp_code"]==c and x["fs_div"]==scope and x.get("currency") and x.get("thstrm_amount") not in (None,"","-") and x.get("frmtrm_amount") not in (None,"","-")]
                    names={x["account_nm"] for x in valid}
                    if names & {"매출액","수익(매출액)"} and names & {"영업이익","영업이익(손실)"}:
                        complete.append([year,report,c]); break
            import hashlib
            key=hashlib.sha256((year+report+",".join(chunk)+datetime.now(timezone.utc).isoformat()).encode()).hexdigest()
            old["batches"][key]=dict(status=status,requested=[[year,report,c] for c in chunk],rows=rows,versions={c:versions[(year,report,c)] for c in chunk},complete=complete,missing=[c for c in chunk if [year,report,c] not in complete],observed_at=datetime.now(timezone.utc).isoformat())
            if status not in ("000","013"):
                old["last_error"]="DART_"+str(status)
                break
        if calls>=4 or old.get("last_error"): break
    old.update(checked_at_utc=datetime.now(timezone.utc).isoformat(),calls=calls,verified=False,historical_eligible=False,warning="Latest API values; missing accounts and period basis require review. Never use as point-in-time evidence.")
    dest.write_text(json.dumps(old,ensure_ascii=False,separators=(",",":"))+"\n")
if __name__=="__main__": main()
