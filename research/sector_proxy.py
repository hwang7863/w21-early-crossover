"""Current-membership sector proxy only; never point-in-time backtest evidence."""
from datetime import timedelta
from .weekly import weekly,week_end
from .sector import sector_history
from .revival import revival_features
from .laggards import classify

def analyze(rows,calendar,asof,mapping):
    membership=mapping.get("membership",{})
    universe=mapping.get("universe_count",0)
    coverage=len(membership)/universe if universe else 0
    # Operational data-quality gate, not an investment signal threshold.
    report=dict(coverage=coverage,mapped_count=len(membership),universe_count=universe,
        verified=False,historical_eligible=False,kind="current_industry_raw_price_proxy",sectors=[],stocks={})
    if coverage<.90:
        report["status"]="insufficient_mapping_coverage"
        return report
    bars=weekly(rows,calendar,asof)
    records=[]
    for code,series in bars.items():
        m=membership.get(code)
        if not m:continue
        for a,b in zip(series,series[1:]):
            if b["week"]-a["week"]!=timedelta(days=7):continue
            records.append(dict(week=b["week"],code=code,sector=m["industry_code"],ret=b["close"]/a["close"]-1,turnover=b["turnover"]))
    history=sector_history(records,asof)
    lookup={(x["week"],x["sector"]):x for x in history}
    latest=week_end(asof if asof.weekday()>=4 else asof-timedelta(days=7))
    sectors={x["sector"]:dict(**x,revival=revival_features(latest,x["sector"],lookup)) for x in history if x["week"]==latest}
    peers={x["code"]:x for x in classify(records,asof) if x["week"]==latest}
    report["sectors"]=list(sectors.values())
    for code,m in membership.items():
        sector=sectors.get(m["industry_code"])
        report["stocks"][code]=dict(industry_code=m["industry_code"],revival=sector["revival"] if sector else None,peer=peers.get(code))
    report["status"]="provisional_proxy_only"
    report["warning"]="Current industry classifications applied retrospectively for exploration only; raw prices, calendar, missing members and theme mismatch may distort results."
    return report
