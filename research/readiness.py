"""Fail-closed research readiness report; no holdout performance is computed."""
import json
from datetime import datetime,timezone
from pathlib import Path
from .backtest import PERIODS

def main():
    p=Path("research/status")
    def load(name):
        f=p/name
        return json.loads(f.read_text()) if f.exists() else {}
    s=load("latest.json"); i=load("industry_mapping.json"); c=load("combined.json")
    markets={x["market"]:x for x in s.get("markets",[])}
    coverage=all(m in markets and markets[m]["oldest"]<="20210601" and markets[m]["newest"]>="20261130" for m in ("KOSPI","KOSDAQ"))
    gates={
        "historical_boundary_coverage":dict(passed=coverage,reason="Date boundaries only; not proof of completeness"),
        "official_session_calendar":dict(passed=False,reason="Independent exchange calendar not connected"),
        "adjusted_prices":dict(passed=False,reason="Corporate action factors and adjusted price lineage not verified"),
        "delisting_and_execution":dict(passed=False,reason="Delisting proceeds and suspension execution not verified"),
        "point_in_time_industries":dict(passed=False,reason="Current DART classifications are not historical membership"),
        "point_in_time_financials":dict(passed=False,reason="Current API financial reports are not receipt-specific historical evidence"),
        "independent_replication":dict(passed=False,reason="No independent reviewers have signed off"),
        "holdout_freeze":dict(passed=False,reason="Holdout remains locked; recent observation scans are not untouched prospective evidence"),
        "portfolio_simulation":dict(passed=False,reason="Event study does not yet model capital allocation or portfolio drawdown")}
    result=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="blocked",periods={k:[str(x) for x in v] for k,v in PERIODS.items()},data_asof=s.get("checked_at_utc"),markets=markets,industry_coverage=i.get("mapped_count",0)/max(i.get("universe_count",0),1),latest_observation=c.get("checked_at_utc"),gates=gates,metrics=None,recommendations=[])
    (p/"research_readiness.json").write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__":main()
