"""Bounded W21 research controller. Never unlocks holdout or issues orders."""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATUS = ROOT / "research/status"
PRIORITIES = [
    ("historical_boundary_coverage", "data", "Extend KOSPI/KOSDAQ history; reconcile boundaries"),
    ("official_session_calendar", "data", "Reconcile official exchange sessions"),
    ("adjusted_prices", "data", "Verify corporate action factors and price lineage"),
    ("delisting_and_execution", "quant", "Verify delisting, suspension and execution"),
    ("point_in_time_industries", "data", "Reconstruct historical industry membership"),
    ("point_in_time_financials", "data", "Verify receipt-specific financial facts"),
    ("portfolio_simulation", "quant", "Validate capital allocation and portfolio drawdown"),
    ("independent_replication", "review", "Obtain genuinely independent signed replication"),
    ("holdout_freeze", "lead", "Register frozen protocol and authorize holdout separately"),
]

def plan(report, tests_ok):
    gates = report.get("gates", {})
    pending = [{"gate": key, "role": role, "task": task,
                "reason": gates.get(key, {}).get("reason", "Evidence missing")}
               for key, role, task in PRIORITIES
               if gates.get(key, {}).get("passed") is not True]
    if not tests_ok:
        pending.insert(0, {"gate": "unit_tests", "role": "quant", "task": "Investigate failing tests", "reason": "Tests did not pass"})
    return {"state": "blocked" if pending else "review_required",
            "next_task": pending[0] if pending else None, "pending": pending,
            "holdout_authorized": False, "production_authorized": False,
            "recommendations": [], "independent_agents_executed": False}

def execute(args, attempts=2, timeout=180):
    records = []
    for i in range(attempts):
        try:
            p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
            records.append({"attempt": i+1, "returncode": p.returncode,
                            "output": (p.stdout + p.stderr)[-12000:]})
            if p.returncode == 0:
                break
        except subprocess.TimeoutExpired:
            records.append({"attempt": i+1, "returncode": 124, "output": "timeout"})
        if i+1 < attempts:
            time.sleep(2)
    return {"command": args, "ok": records[-1]["returncode"] == 0, "attempts": records}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="research/status/harness.json")
    args = parser.parse_args()
    steps = [execute([sys.executable, "-m", "research.readiness"]),
             execute([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"])]
    report = {}
    try:
        if steps[0]["ok"]:
            report = json.loads((STATUS / "research_readiness.json").read_text())
    except (OSError, ValueError):
        pass
    result = plan(report, all(s["ok"] for s in steps))
    result.update(checked_at_utc=datetime.now(timezone.utc).isoformat(),
                  evidence_sha256=hashlib.sha256(json.dumps(report, sort_keys=True).encode()).hexdigest(),
                  steps=steps, mode="bounded deterministic orchestration; reviewer tasks only")
    out = ROOT / args.output
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k != "steps"}, indent=2))
    return 0 if all(s["ok"] for s in steps) and report else 1

if __name__ == "__main__":
    raise SystemExit(main())
