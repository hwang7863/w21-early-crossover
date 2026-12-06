"""Receipt metadata checks do not certify latest API amounts."""
from datetime import datetime

def receipt_gate(row, receipts, sessions, *, calendar_verified=False, original_amount_verified=False):
    receipt=row.get("rcept_no")
    doc=receipts.get(receipt)
    result=dict(receipt=receipt,verified=False,historical_eligible=False,available_on=None)
    if not doc or doc.get("corp_code")!=row.get("corp_code"):
        return dict(result,reason="receipt_missing_or_mismatch")
    result["correction"]="정정" in doc.get("report_nm","")
    try:
        published=datetime.strptime(doc["rcept_dt"],"%Y%m%d").date().isoformat()
    except (KeyError,TypeError,ValueError):
        return dict(result,reason="publication_date_invalid")
    result["published_on"]=published
    if not calendar_verified:
        return dict(result,reason="official_calendar_unverified")
    later=sorted(s for s in sessions if s>published)
    if not later:
        return dict(result,reason="next_session_missing")
    result["available_on"]=later[0]
    if not original_amount_verified:
        return dict(result,reason="receipt_specific_amount_unverified")
    return dict(result,reason="requires_period_scope_and_currency_review")
