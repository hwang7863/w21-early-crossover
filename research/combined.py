"""Join provisional observations without promoting unknowns to recommendations."""
import json
from pathlib import Path
from datetime import datetime,timezone

def both(a,b):
    if a is False or b is False:return False
    if a is None or b is None:return None
    return True

def main():
    p=Path("research/status")
    scan=json.loads((p/"candidates.json").read_text())
    fin=json.loads((p/"financial_metrics.json").read_text())
    if fin["source_scan"]!=scan["checked_at_utc"]:raise ValueError("financial report belongs to another scan")
    financial={x["code"]:x for x in fin["companies"]}
    proxy=scan.get("industry_proxy",{})
    observations=[]
    for s in scan["candidates"]:
        f=financial.get(s["code"],{})
        sector=proxy.get("stocks",{}).get(s["code"],{})
        revival=sector.get("revival") or {}
        peer=sector.get("peer") or {}
        cross=s["phase"]=="cross"
        bottom=cross and s["base_reversal"]
        profit=f.get("turnaround_qoq")
        yoy=f.get("turnaround_yoy")
        early=revival.get("early_revival")
        observations.append(dict(code=s["code"],name=s.get("name"),medium=s["medium"],week=s["week"],technical=s,
            financial=f,industry_proxy=sector,
            flags=dict(A1_cross_base=bottom,P1_bottom_profit=both(bottom,profit),F2_cross_profit_yoy=both(cross,yoy),
                R2_early_revival=both(bottom,early),R3_confirmed_revival=both(bottom,revival.get("revived")),
                R5_revival_laggard_profit=both(both(both(bottom,early),peer.get("emerging_laggard")),profit)),
            verified=False))
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),source_scan=scan["checked_at_utc"],latest_paired_date=scan["latest_paired_date"],latest_completed_week=scan["latest_completed_week"],
        sector_status=proxy.get("status","not_available"),sector_coverage=proxy.get("coverage",0),
        unique_stock_count=len({x["code"] for x in observations}),signal_count=len(observations),observations=observations,
        recommendations=[],warning="Exploratory raw-price and current API data only. No validated calendar, adjusted prices, historical memberships or independent validation. Unknown flags remain null.")
    (p/"combined.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
