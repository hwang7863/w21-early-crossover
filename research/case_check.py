"""One-stock look-back: week by week, did the owner's uptrend_rebreak pattern fire, which parts held, and how far
the close was above the rest-period low. Diagnostic only (no rule, no result). Name from CASE_NAME."""
import json,os
from datetime import timedelta
from pathlib import Path
from .live_scan import load_recent
from .weekly import weekly,week_end
from .exploratory_pullback import patterns,ma
from .signal_fields import weekly_fields

def parts(b,i):
    c=[x["close"] for x in b]
    m5,m5p,m10,m10p=ma(c,i,5),ma(c,i-1,5),ma(c,i,10),ma(c,i-1,10)
    m20,m60,m60b=ma(c,i,20),ma(c,i,60),ma(c,i-8,60)
    return dict(cross_5_over_10=bool(m5>m5p and m5p<=m10p and m5>m10),m60_rising=bool(m60>m60b),m20_above_m60=bool(m20>m60),
        close_above_m60=bool(c[i]>m60),m20_up_10pct_in_20w=bool(m20>=ma(c,i-20,20)*1.10),
        rested_2w_5_below_10=sum(ma(c,k,5)<ma(c,k,10) for k in range(i-8,i))>=2,
        rest_shallow_5_ge_97pct_of_20=all(ma(c,k,5)>=ma(c,k,20)*.97 for k in range(i-8,i)))

def main():
    name=os.environ.get("CASE_NAME","지씨지놈")
    rows,calendar,names,asof,counts,quality=load_recent(weeks=int(os.environ.get("CASE_WEEKS","120")))
    for x in rows:
        for k in ("open","high","low","close","turnover"):x[k]=float(x[k])
    code=next(k for k,v in names.items() if v==name)
    wb=weekly([x for x in rows if x["code"]==code],calendar,week_end(asof if asof.weekday()>=4 else asof-timedelta(days=7)))[code]
    fired={i:p for i,p,_ in patterns(wb)}
    out=[]
    for i,x in enumerate(wb):
        if str(x["week"])<os.environ.get("CASE_FROM","2025-01-01"):continue
        f=weekly_fields(wb,i) or {}
        out.append(dict(week=str(x["week"]),high=x["high"],low=x["low"],close=x["close"],turnover_bn=round(x["turnover"]/1e9,1),pattern=fired.get(i),
            extension=round(f["extension"],3) if f else None,rest_depth=round(f["rest_depth"],3) if f else None,
            history_weeks=i+1,**(parts(wb,i) if i>=68 else {})))
    Path("research/status/case_check.json").write_text(json.dumps(dict(name=name,code=code,data_through=str(asof),first_week=str(wb[0]["week"]),loaded_weeks=len(wb),
        price_basis="raw (recent corporate actions not adjusted)",weeks=out),ensure_ascii=False,indent=1)+"\n")
    for w in out:print(w)
if __name__=="__main__":main()
