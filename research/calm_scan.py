"""Watch list: liquid common shares (20-session mean turnover >= 3bn KRW) whose machine-found calm_trend holds now
(signal_fields.calm_trend, frozen 2026-12-15: 60-session daily volatility <= 3.07% and the 20-week line not down more
than 1.6% over 4 weeks), measured at the last completed week. Raw prices. The rule passed its holdout as a whole
sample; no ordering inside the list was tested, so rows are sorted by turnover only. Not a recommendation."""
import json
from collections import defaultdict
from datetime import datetime,timedelta,timezone
from pathlib import Path
from .live_scan import load_recent
from .weekly import weekly,week_end
from .exploratory_fair import common_share
from .signal_fields import calm_trend,liquidity20,pop_settle

def main():
    rows,calendar,names,asof,counts,quality=load_recent(weeks=40)
    for x in rows:
        for k in ("open","high","low","close","turnover"):x[k]=float(x[k])
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    for s in by.values():s.sort(key=lambda x:x["date"])
    lw=week_end(asof if asof.weekday()>=4 else asof-timedelta(days=7))
    bars=weekly(rows,calendar,lw);out=[]
    for code,b in bars.items():
        if not common_share(code,names.get(code)) or not b or b[-1]["week"]!=lw:continue
        s=by[code];liq=liquidity20(s,lw)
        if not liq or liq<3e9:continue
        i=len(b)-1;ct=calm_trend(s,lw,b,i)
        if not ct.get("calm_trend"):continue
        ps=pop_settle(b,i) or {}
        out.append(dict(name=names.get(code),code=code,week_close=b[i]["close"],turnover20_eok=round(liq/1e8,1),
            volatility60_pct=round(ct["volatility60"]*100,2),slope_20w_pct=round(ct["slope_20w"]*100,2),
            pop_pct=round(ps["pop"]*100,1) if ps.get("pop") is not None else None,
            pullback_pct=round(ps["pullback"]*100,1) if ps.get("pullback") is not None else None))
    out.sort(key=lambda r:-r["turnover20_eok"])
    Path("research/status/calm_scan.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        data_through=str(asof),week=str(lw),count=len(out),stocks=out,
        warning="Machine-found condition (small edge, about +0.8%p per trade in its holdout); raw prices; unproven per stock; not a recommendation."),
        ensure_ascii=False,indent=1)+"\n")
    print(len(out),json.dumps(out[:25],ensure_ascii=False))
if __name__=="__main__":main()
