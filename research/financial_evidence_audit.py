"""Audit traceability and calendar evidence for exploratory financial comparisons."""

import json
import re
from collections import Counter
from datetime import date, timedelta
from pathlib import Path


DART_VIEWER = "https://dart.fss.or.kr/dsaf001/main.do?rcpNo="


def reviewed_days(calendar):
    days = {}
    for row in calendar.get("dates", []):
        if row.get("reviewed") is not True or not row.get("source_url"):
            continue
        day = date.fromisoformat(row["date"])
        status = row["status"]
        if day in days or status not in ("closed", "session"):
            raise ValueError("invalid reviewed trading calendar evidence")
        days[day] = status
    return days


def next_reviewed_session(received, days):
    day = received + timedelta(days=1)
    while days.get(day) == "closed":
        day += timedelta(days=1)
    return day.isoformat() if days.get(day) == "session" else None


def audit(review, inventory, archives, calendar):
    days = reviewed_days(calendar)
    scopes_by_receipt = {}
    for scope, checks in review.get("comparative_checks", {}).items():
        for receipt, row in checks.items():
            if row.get("status") == "candidate_same_receipt_yoy":
                scopes_by_receipt.setdefault(receipt, {})[scope] = row

    receipts = {}
    for receipt, scopes in sorted(scopes_by_receipt.items()):
        filing = inventory.get(receipt, {})
        archive = archives.get(receipt, {})
        receipt_date = filing.get("rcept_dt", "")
        report_name = filing.get("report_nm") or ""
        digest = archive.get("archive_sha256") or ""
        metadata_matches = bool(
            re.fullmatch(r"[0-9]{14}", receipt)
            and receipt == filing.get("rcept_no") == archive.get("receipt")
            and re.fullmatch(r"[0-9]{8}", receipt_date)
            and receipt_date == receipt[:8] == archive.get("received")
            and filing.get("corp_code") == archive.get("corp_code")
            and report_name and report_name == archive.get("report_name")
            and all(
                (row.get("received"), row.get("corp_code"), row.get("report_name"))
                == (receipt_date, filing.get("corp_code"), report_name)
                for row in scopes.values()
            )
        )
        archive_recorded = bool(
            re.fullmatch(r"[0-9a-f]{64}", digest) and archive.get("members")
        )
        calendar_session = (
            next_reviewed_session(date.fromisoformat(
                f"{receipt_date[:4]}-{receipt_date[4:6]}-{receipt_date[6:]}"
            ), days)
            if metadata_matches else None
        )
        receipts[receipt] = {
            "scopes": sorted(scopes),
            "received": receipt_date or None,
            "report_name": report_name or None,
            "correction": report_name.startswith(("[기재정정]", "[첨부정정]")),
            "viewer_url": DART_VIEWER + receipt if metadata_matches else None,
            "metadata_matches": metadata_matches,
            "archive_sha256_recorded": archive_recorded,
            "withdrawal_flag": "철" in (filing.get("rm") or ""),
            "calendar_next_session": calendar_session,
            "historical_eligible": False,
        }

    summary = Counter(dict.fromkeys((
        "receipts", "receipt_metadata_matched", "archive_hashes_recorded",
        "correction_receipts", "withdrawal_flags", "next_sessions_evidenced", "historical_eligible",
    ), 0))
    for row in receipts.values():
        summary["receipts"] += 1
        summary["receipt_metadata_matched"] += int(row["metadata_matches"])
        summary["archive_hashes_recorded"] += int(row["archive_sha256_recorded"])
        summary["correction_receipts"] += int(row["correction"])
        summary["withdrawal_flags"] += int(row["withdrawal_flag"])
        summary["next_sessions_evidenced"] += int(row["calendar_next_session"] is not None)
        summary["historical_eligible"] += int(row["historical_eligible"])

    return {
        "source_review_utc": review.get("checked_at_utc"),
        "source_xbrl_utc": review.get("source_pilot"),
        "reviewed_calendar_days": len(days),
        "counts": dict(summary),
        "receipts": receipts,
        "warning": "Recorded hashes identify previously fetched archives. Source document values "
                   "still require review. Calendar dates exclude receipt day and require evidence "
                   "for each intervening date. No historical eligibility is granted.",
    }


def main():
    folder = Path("research/status/recent_pilot")
    calendar_file = Path("research/evidence/krx_calendar.json")
    calendar = json.loads(calendar_file.read_text()) if calendar_file.exists() else {}
    review = json.loads((folder / "historical_fact_review.json").read_text())
    inventory = json.loads((folder / "historical_filings.json").read_text())
    archives = json.loads((folder / "historical_xbrl_pilot.json").read_text())
    report = audit(review, inventory["receipts"], archives["receipts"], calendar)
    (folder / "financial_evidence_audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
