"""Raw price continuity audit; flags are not adjustment factors."""
from collections import defaultdict
from math import isfinite

def audit(rows,calendar):
    dates={d:i for i,d in enumerate(calendar)}
    groups=defaultdict(list)
    for x in rows:groups[x["code"]].append(x)
    findings={}
    for code,series in groups.items():
        issues=[]
        series.sort(key=lambda x:x["date"])
        for a,b in zip(series,series[1:]):
            if dates[b["date"]]-dates[a["date"]]!=1:
                issues.append(dict(date=str(b["date"]),kind="missing_or_nontrading_session"))
                continue
            ratio=float(b["close"]/a["close"])
            if not isfinite(ratio) or ratio<.69 or ratio>1.31:
                issues.append(dict(date=str(b["date"]),kind="large_raw_price_discontinuity",ratio=ratio))
        if issues:findings[code]=issues
    return dict(status="screening_only",adjusted_prices_verified=False,calendar_verified=False,
        stocks_checked=len(groups),stocks_flagged=len(findings),findings=findings,
        warning="A discontinuity may reflect corporate actions, price-limit exceptions or data defects. Absence of flags does not verify adjusted prices. No adjustment applied.")
