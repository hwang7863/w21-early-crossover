"""Owner condition check on recent raw prices (not a recommendation, not validated).

Conditions (owner, 2026-12-11): weekly bottom golden cross (SMA5 over SMA20/21 after a >=30% drawdown
and >=10% rebound), sector leader (prior 3-week return in the top 20% of current-industry peers),
volume-backed rebound in the 4 weeks to the signal, and recent attention (top-30 daily turnover in its
market within 20 sessions; proxy for real-time search ranking). Reports the named codes in detail
(W21_SCREEN_CODES, comma separated 6-digit codes) and every stock meeting all conditions with a cross
in the last 3 completed weeks. Raw prices: corporate actions are not adjusted here.
"""
import json,os
from datetime import datetime,timezone,timedelta
from pathlib import Path
from .live_scan import load_recent
from .weekly import weekly,signal,week_end
from .exploratory_ma_stack import stack_signals
from .exploratory_leaders import attention_days,recently_attended,volume_rebound,peer_kinds
from .exploratory_user_exits import index_trend,trend_at

def check(code,bars,info,attention,calendar,trend,names,recent_weeks=8):
    out=dict(code=code,name=names.get(code),weeks=[])
    if len(bars)<27:return dict(out,status="insufficient_history",bars=len(bars))
    cross=None
    for i in range(max(26,len(bars)-recent_weeks),len(bars)):
        w=bars[i]["week"];row=dict(week=str(w),close=bars[i]["close"],turnover_ratio=None)
        base=[b["turnover"] for b in bars[max(0,i-20):i]]
        if base:row["turnover_ratio"]=round(bars[i]["turnover"]/(sum(base)/len(base)),2)
        row["week_return"]=round(bars[i]["close"]/bars[i-1]["close"]-1,4)
        for medium in (20,21):
            s=signal(bars[:i+1],medium)
            if s:
                row[f"phase_{medium}"]=s["phase"];row["sma5"]=round(s["sma5"],1);row[f"sma{medium}"]=round(s["sma_medium"],1)
                row["drawdown"]=round(s["drawdown"],3);row["rebound"]=round(s["rebound"],3);row["base_reversal"]=s["base_reversal"]
                if s["phase"]=="cross" and s["base_reversal"]:cross=dict(week=str(w),medium=medium)
        closes=[b["close"] for b in bars[:i+1]]
        for n in (5,10,20,60):row[f"ma{n}"]=round(sum(closes[-n:])/n,1) if len(closes)>=n else None
        row["above"]=[n for n in (10,20,60) if row["ma5"] and row[f"ma{n}"] and row["ma5"]>row[f"ma{n}"]]
        p=info(code,w);row["sector_kind"]=p["kind"]
        row["attention_20d"]=recently_attended(attention.get(code,[]),calendar,w)
        row["volume_rebound_4w"]=volume_rebound(bars,w)
        row.update(trend_at(trend,code.split(":")[0],w))
        out["weeks"].append(row)
    last=out["weeks"][-1]
    out["latest_cross"]=cross
    out["ma_stack_signals"]=[dict(week=str(w),type=t) for w,t,_ in stack_signals(bars,first=str(bars[max(0,len(bars)-recent_weeks)]["week"]))]
    out["meets_all_latest_week"]=bool(cross and last["sector_kind"]=="leader" and last["attention_20d"] and last["volume_rebound_4w"])
    out["attention_sessions_20d"]=len([d for d in attention.get(code,[]) if d>calendar[-21]]) if len(calendar)>21 else None
    return out

def main():
    rows,calendar,names,asof,counts,quality=load_recent(weeks=70)
    for x in rows:
        for k in ("open","high","low","close","turnover"):x[k]=float(x[k])
    last_week=week_end(asof if asof.weekday()>=4 else asof-timedelta(days=7))
    bars=weekly(rows,calendar,last_week)
    mapping=json.loads(Path("research/status/industry_mapping.json").read_text())
    info=peer_kinds(rows,calendar,last_week,mapping["membership"],bars)
    attention=attention_days(rows);trend=index_trend(rows,calendar)
    wanted=[c.strip() for c in os.environ.get("W21_SCREEN_CODES","").split(",") if c.strip()]
    named=[]
    for c in wanted:
        code=next((k for k in bars if k.split(":")[1]==c),None)
        r=check(code,bars[code],info,attention,calendar,trend,names) if code else dict(code=c,status="not_found")
        if code:
            daily=sorted((x for x in rows if x["code"]==code),key=lambda x:x["date"])[-30:]
            r["daily"]=[dict(date=str(x["date"]),open=x["open"],high=x["high"],low=x["low"],close=x["close"],turnover=x["turnover"]) for x in daily]
        named.append(r)
    matches=[]
    for code,b in bars.items():
        r=check(code,b,info,attention,calendar,trend,names,recent_weeks=3)
        if r.get("latest_cross") and any(w.get("sector_kind")=="leader" and w.get("attention_20d") and w.get("volume_rebound_4w") for w in r["weeks"]):
            matches.append(dict(code=code,name=r["name"],cross=r["latest_cross"],latest=r["weeks"][-1]))
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),latest_paired_date=str(asof),latest_completed_week=str(last_week),
        price_basis="raw",named=named,matches_all_conditions=sorted(matches,key=lambda x:x["cross"]["week"]),
        recommendations=[],warning="Owner conditions on raw prices; not validated (in-sample exploration only), not a recommendation.")
    p=Path("research/status/owner_screen.json");p.write_text(json.dumps(report,ensure_ascii=False,default=str,indent=1)+"\n")
    print("written",p,len(matches))
if __name__=="__main__":main()
