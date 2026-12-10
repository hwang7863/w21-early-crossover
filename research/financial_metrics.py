"""Current reported quarter comparisons, not point-in-time backtest evidence."""
import json,re
from pathlib import Path
from datetime import datetime,timezone
from .dart_client import current_statement,Budget

def amount(s):
    s=str(s or "").replace(",","").strip()
    if not re.fullmatch(r"-?\d+",s): return None
    return int(s)

def extract(rows, field, ids, names, receipts, corp, report):
    matches=[x for x in rows if x.get("sj_div") in ("IS","CIS") and (x.get("account_id") in ids or x.get("account_nm","").replace(" ","") in names)]
    if not matches: return None
    values=set()
    for x in matches:
        if x.get("rcept_no") not in receipts or x.get("corp_code")!=corp or x.get("reprt_code")!=report or x.get("bsns_year")!="2026" or x.get("currency")!="KRW": return None
        v=amount(x.get(field))
        if v is None: return None
        values.add((v,x["rcept_no"]))
    if len(values)!=1:return None
    v,receipt=values.pop()
    return {"amount":v,"receipt":receipt}

def main():
    folder=Path("research/status")
    d=json.loads((folder/"financial_discovery.json").read_text())
    scan=json.loads((folder/"candidates.json").read_text())
    if d["source_scan"]!=scan["checked_at_utc"]: raise ValueError("stale filing inventory")
    output=[]
    budget=Budget("W21_DART_METRICS_SECONDS",360)
    for n,company in enumerate(d["companies"],1):
        corp=company.get("corp_code")
        item=dict(code=company["code"],status="unavailable",verified=False,historical_eligible=False)
        budget.progress("financial_metrics",n,len(d["companies"]))
        if corp and budget.exhausted():item["status"]="not_queried_time_budget"
        elif corp and company.get("status")=="not_queried_time_budget":item["status"]="not_queried_time_budget"
        elif corp:
            try:
                receipts={x["rcept_no"] for x in company.get("filings",[]) if "(2026.09)" in x.get("report_nm","") or "(2026.06)" in x.get("report_nm","")}
                a=current_statement(corp,2026,"11014")["rows"]
                b=current_statement(corp,2026,"11012")["rows"]
                def op(rows,field,report):
                    return extract(rows,field,{"dart_OperatingIncomeLoss","ifrs-full_ProfitLossFromOperatingActivities"},{"영업이익","영업이익(손실)","영업손실"},receipts,corp,report)
                def rev(rows,field,report):
                    return extract(rows,field,{"ifrs-full_Revenue"},{"매출액","수익(매출액)","영업수익"},receipts,corp,report)
                fields=dict(op_q3=op(a,"thstrm_amount","11014"),op_q2=op(b,"thstrm_amount","11012"),op_yoy=op(a,"frmtrm_q_amount","11014"),sales_q3=rev(a,"thstrm_amount","11014"),sales_yoy=rev(a,"frmtrm_q_amount","11014"))
                item.update(fields)
                def val(k):return fields[k]["amount"] if fields[k] else None
                cur,prev,yoy,sales,old_sales=map(val,fields)
                item.update(status="reported_provisional" if cur is not None else "unresolved_account_or_receipt",scope="CFS",currency="KRW",turnaround_qoq=None if cur is None or prev is None else cur>0 and prev<0,turnaround_yoy=None if cur is None or yoy is None else cur>0 and yoy<0,operating_growth_yoy=None if cur is None or yoy is None or yoy<=0 else cur/yoy-1,revenue_growth_yoy=None if sales is None or old_sales is None or old_sales<=0 else sales/old_sales-1,operating_margin=None if cur is None or sales is None or sales<=0 else cur/sales)
            except Exception as e:item["status"]="request_or_parse_failed_"+type(e).__name__
        output.append(item)
    (folder/"financial_metrics.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),source_scan=d["source_scan"],historical_eligible=False,companies=output,warning="Current API statement values only. Receipt-specific original and restatements require independent verification; missing values are not zero."),ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
