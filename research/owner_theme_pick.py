"""Watch list (owner, 2026-12-19: "내 가설을 합쳐서 보니까 이런 종목이 있더라. 골든 크로스가 나려고 하는 종목들"). Unproven,
no test. Universe: members of themes the flow board (research/status/theme_regime.json) calls 뜨는 중 or 반등 중. Each stock
is checked at its last completed week against OWNER_HYPOTHESIS points, as the researcher reads them:
  rise_settle : a peak in weeks i-26..i-2 >= 40% above the lowest low of the 12 weeks up to it, then a low >= 30% under it
  strong_rise : the biggest weekly turnover of those 12 weeks >= 3x the median weekly turnover of the 26 weeks before
  quiet       : mean turnover of the last 4 weeks <= mean of the last 26 weeks
  tide_ok     : the 60-week line is not lower than 8 weeks ago (point 6: the whole chart is not heading down)
  cross       : 'crossed' = 5w line rose above both 10w and 20w lines within the last 3 weeks; 'about' = 5w rising and
                within 10% under the higher of them; 'above' = above for longer; 'below' = otherwise
Added 2026-12-19 (after the owner rejected 우리넷 "너무 이미 많이 올랐는데" and set point 6 (나) 상승도 약하고 (다) 전체적인
차트가 다 내려가고): gap5_pct = how far the close is above the 5-week line; up_8w_pct = close vs the lowest low of the last 8
weeks. short_list = strong_rise and tide_ok and cross in (crossed, about), the closest to the 5-week line first. No cut is set
for "too high"; the numbers are shown for the owner to judge.
The theme itself being alive is the owner's call (point 6); the list only shows which theme a stock came from."""
import json
from datetime import datetime,timedelta,timezone
from pathlib import Path
from statistics import mean,median
from .live_scan import load_recent
from .weekly import weekly,week_end,last_completed
from .theme_regime import baskets

MIN_PRICE=3000  # owner 2026-12-21: "3000원정도 기준부터" (OWNER_HYPOTHESIS 6-라)
MIN_CAP=1e11    # owner 2026-12-21: "그래1000억" (market cap = last close x KRX listed shares)

def ma(c,k,n):return sum(c[k-n+1:k+1])/n if k>=n-1 else None

def check(b,i):
    c=[x["close"] for x in b];t=[x["turnover"] for x in b];out={}
    rs=None
    for p in range(max(13,i-26),i-1):
        peak=b[p]["high"];base=min(x["low"] for x in b[p-12:p+1]);low=min(x["low"] for x in b[p+1:i+1])
        if base and peak/base-1>=.40 and low<=peak*.70:rs=(p,peak,base,low)
    out["rise_settle"]=rs is not None
    if rs:
        p,peak,base,low=rs;out.update(peak_week=str(b[p]["week"]),rise_pct=round((peak/base-1)*100,1),drop_pct=round((1-low/peak)*100,1))
        pre=t[max(0,p-38):p-12];out["strong_rise"]=bool(pre and max(t[p-12:p+1])>=3*median(pre))
    else:out["strong_rise"]=None
    out["quiet"]=i>=26 and mean(t[i-4:i])<=mean(t[i-26:i])
    out["tide_ok"]=(ma(c,i,60) is not None and ma(c,i-8,60) is not None and ma(c,i,60)>=ma(c,i-8,60))
    hi=lambda k:max(ma(c,k,10),ma(c,k,20))
    above=lambda k:ma(c,k,5)>hi(k)
    if above(i):
        out["cross"]="crossed" if any(not above(k) for k in range(i-3,i)) else "above"
    elif ma(c,i,5)>ma(c,i-1,5) and ma(c,i,5)>=hi(i)*.90:out["cross"]="about"
    else:out["cross"]="below"
    out.update(close=c[i],line5=round(ma(c,i,5)),line10=round(ma(c,i,10)),line20=round(ma(c,i,20)),line60=round(ma(c,i,60)) if ma(c,i,60) else None,
        box_top=max(x["high"] for x in b[i-4:i]),gap5_pct=round((c[i]/ma(c,i,5)-1)*100,1),
        up_8w_pct=round((c[i]/min(x["low"] for x in b[i-7:i+1])-1)*100,1),turnover_week_eok=round(t[i]/1e8))
    out["owner_points"]=sum(bool(out[k]) for k in ("rise_settle","strong_rise","quiet","tide_ok"))
    return out

def reappear(days,upto):
    """name -> dates it rose in the owner's theme screenshots, up to the data date."""
    out={}
    for d in days:
        if d["date"]<=upto:
            for n in {n for t in d["themes"] for n,x in t["stocks"] if x and x>0}:out.setdefault(n,[]).append(d["date"])
    return out

def overlap(rows,log,asof,entries):
    """Owner 2026-12-28: theme stocks that rested and turn again AND fit the hypothesis. Watch list, unproven: named in a screenshot, tide_ok,
    5w line just crossed or about to, close within 15% of the 5-week line, price rule. ours = rules that logged it before (forward log)."""
    seen=reappear(log,str(asof));out={}
    for r in rows:
        if r["name"] in seen and r["close"]>=MIN_PRICE and (r["market_cap_eok"] or 0)*1e8>=MIN_CAP and r["tide_ok"] and r["cross"] in ("crossed","about") and r["gap5_pct"]<=15:
            out.setdefault(r["code"],dict(r,theme_dates=seen[r["name"]],ours=sorted({e["rule"] for e in entries if e["code"]==r["code"] and e["rule"] not in ("owner_pick","owner_reject")})))
    return sorted(out.values(),key=lambda r:(-r["owner_points"],r["gap5_pct"]))

def main():
    board=json.loads(Path("research/status/theme_regime.json").read_text())
    live={r["theme"]:r["stage"] for r in board["themes"] if r["stage"] in ("뜨는 중","반등 중")}
    rows,calendar,names,asof,counts,quality=load_recent(weeks=90)
    for x in rows:
        for k in ("open","high","low","close","turnover"):x[k]=float(x[k])
    lw=last_completed(asof)
    cap={}
    for x in sorted(rows,key=lambda x:x["date"]):
        if x.get("listed_shares"):cap[x["code"]]=x["close"]*float(x["listed_shares"])
    bars=weekly(rows,calendar,lw);code_of={v:k for k,v in names.items()};res=[]
    for theme,members in baskets().items():
        if theme not in live:continue
        for n in members:
            c=code_of.get(n);b=bars.get(c)
            if not b or b[-1]["week"]!=lw or len(b)<70:continue
            res.append(dict(name=n,code=c,theme=theme,theme_stage=live[theme],week=str(lw),market_cap_eok=round(cap[c]/1e8) if c in cap else None,**check(b,len(b)-1)))
    order={"crossed":0,"about":1,"above":2,"below":3}
    res.sort(key=lambda r:(order[r["cross"]],-r["owner_points"]))
    seen=set();short=[]
    for r in sorted(res,key=lambda r:r["gap5_pct"]):
        if r["close"]>=MIN_PRICE and (r["market_cap_eok"] or 0)*1e8>=MIN_CAP and r["strong_rise"] and r["tide_ok"] and r["cross"] in ("crossed","about") and r["code"] not in seen:seen.add(r["code"]);short.append(r)
    log=json.loads(Path("research/theme_log.json").read_text())["days"];ent=json.loads(Path("research/status/forward_log.json").read_text())["entries"].values()
    every=[dict(name=n,code=code_of[n],market_cap_eok=round(cap[code_of[n]]/1e8),**check(bars[code_of[n]],len(bars[code_of[n]])-1)) for n in reappear(log,str(asof))
        if code_of.get(n) in bars and code_of[n] in cap and len(bars[code_of[n]])>=70 and bars[code_of[n]][-1]["week"]==lw]
    over=overlap(every,log,asof,ent)
    from . import dart_multi
    from .exploratory_earnings import earnings_lookup
    from .hw520_scan import attach_earnings
    attach_earnings(over+short,asof,earnings_lookup(dart_multi.build(dart_multi.load())[0]))
    print("OVERLAP",len(every),len(over))
    Path("research/status/owner_theme_pick.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        data_through=str(asof),week=str(lw),live_themes=live,short_list=short,overlap=over,stocks=res,
        warning="Researcher's reading of the owner's points; unproven; raw prices; not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    for r in res:print(r)
if __name__=="__main__":main()
