"""Diagnostic (owner 2026-12-22: "sfa반도체라던가 삼성화제 같은건 지씨지놈 같은건 너가 못찾아줬던거아냐 이기준에선?"):
for named stocks and each of the last 6 completed weeks, which HW520 / Minervini-breakout / cross-week conditions held,
using the same definitions as forward_log.minervini_signals (raw prices). Read-only; changes no rule."""
import json
from collections import defaultdict
from datetime import datetime,timezone,timedelta
from pathlib import Path
from .live_scan import load_recent
from .weekly import weekly,week_end
from .exploratory_owner_mix import week_features
from .exploratory_hw_cross import week_features as cross_features
from .exploratory_fair import common_share,features as daily_features,LIQ

NAMES=["지씨지놈","SFA반도체","삼성화재","삼성생명","미래에셋생명","현대차","한컴위드","우리넷","한국피아이엠","두산테스나"]

def conditions(f):
    c=f["close"]
    return {"30·40주선 위":c>f["ma30"] and c>f["ma40"],"30주>40주":f["ma30"]>f["ma40"],"40주선 상승":f["ma40"]>f["ma40_4"],
        "10주>30주, 종가>10주":f["ma10"]>f["ma30"] and c>f["ma10"],"1년 저점+30%":c>=1.3*f["lo52"],"1년 고점 25% 이내":c>=.75*f["hi52"],
        "상대강도 70+":f["rs"]>=70,"6주 고점 돌파":c>f["high6"],"거래대금 1.5배":(f["rebreak_volume"] or 0)>=1.5,
        "5주선 20주선 돌파(4주내)":bool(f["w21"]),"5주선 10·20·120 뚫는 주":f.get("xa")}

def main():
    rows,calendar,names,asof,counts,quality=load_recent(weeks=130)
    last=week_end(asof if asof.weekday()>=4 else asof-timedelta(days=7))
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    byname={v:k for k,v in names.items()};out={}
    weeks=[last-timedelta(days=7*k) for k in range(5,-1,-1)]
    for w in weeks:
        bars=weekly(rows,calendar,w);pool=[]
        for code,b in bars.items():
            if not b or b[-1]["week"]!=w or not common_share(code,names.get(code)):continue
            i=len(b)-1
            if i<64 or any((b[k]["week"]-b[k-1]["week"]).days!=7 for k in range(i-63,i+1)):continue
            s=sorted((x for x in by[code] if x["date"]<=w),key=lambda x:x["date"]);d=daily_features(s,len(s))
            if not d or d["turn"]<LIQ:continue
            f=week_features(b,i)
            if not f:continue
            x=cross_features(b,i);f["xa"]=x.get("xa") if x else None;pool.append((code,f))
        pool.sort(key=lambda t:t[1]["r26"]);n=len(pool)
        for k,(code,f) in enumerate(pool):f["rs"]=100*k/(n-1) if n>1 else 50
        fx=dict(pool)
        for nm in NAMES:
            code=byname.get(nm);f=fx.get(code)
            if f is None:out.setdefault(nm,{})[str(w)]="표본 밖 (거래대금 30억 미만·자료 부족 등)";continue
            cond=conditions(f);tt=all(v for k,v in cond.items() if k not in("6주 고점 돌파","거래대금 1.5배","5주선 20주선 돌파(4주내)","5주선 10·20·120 뚫는 주"))
            mb=tt and cond["6주 고점 돌파"] and cond["거래대금 1.5배"]
            out.setdefault(nm,{})[str(w)]=dict(minervini_breakout=mb,hw520=mb and cond["5주선 20주선 돌파(4주내)"],
                hw_cross_bo=bool(cond["5주선 10·20·120 뚫는 주"]) and cond["6주 고점 돌파"] and cond["거래대금 1.5배"],
                failed=[k for k,v in cond.items() if not v],rs=round(f["rs"],1))
    Path("research/status/hw520_check.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        data_through=str(asof),weeks=[str(w) for w in weeks],stocks=out),ensure_ascii=False,indent=1,default=str)+"\n")
    print("ok")
if __name__=="__main__":main()
