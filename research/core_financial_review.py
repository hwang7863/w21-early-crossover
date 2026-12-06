"""Review discovery coverage without promoting latest values to historical facts."""
import json
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
from .core_receipt import receipt_gate
from .core_quarter import amount

def main():
    root=Path("research/status")
    source=json.loads((root/"core_financial_discovery.json").read_text())
    receipts=json.loads((root/"historical_filings.json").read_text())["receipts"]
    requested=set()
    complete=set()
    review={}
    for batch in source["batches"].values():
        requested.update(tuple(v) for v in batch["requested"])
        complete.update(tuple(v) for v in batch.get("complete",[]))
        for row in batch["rows"]:
            key=tuple(row.get(k) for k in ("corp_code","rcept_no","bsns_year","reprt_code","fs_div","account_nm"))
            gate=receipt_gate(row,receipts,[],calendar_verified=False)
            gate["amount_parseable"]=amount(row.get("thstrm_amount")) is not None
            gate["prior_amount_parseable"]=amount(row.get("frmtrm_amount")) is not None
            gate["period_basis"]="unverified"
            review[key]=gate
    missing=sorted(requested-complete)
    output=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),requested=len(requested),candidate_complete=len(complete),missing=[list(v) for v in missing],review_counts=dict(Counter(v["reason"] for v in review.values())),review=[dict(identity=list(k),**v) for k,v in review.items()],verified=False,historical_eligible=False,verified_quarters=0)
    (root/"core_financial_review.json").write_text(json.dumps(output,ensure_ascii=False,separators=(",",":"))+"\n")
if __name__=="__main__": main()
