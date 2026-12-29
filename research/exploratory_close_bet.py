"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-29 close bet). Owner: "예를들면 인터렉스가 27프로됨 근데 내일 10%또 오를거같아서", "종가베팅이구나 그게", "웅".
Event day D (adjusted daily prices): close +20% .. +30.5% above the previous traded close (more is a price-basis break, not trading), turnover on D
>= 30억, common share, owner price rule on D (raw close >= 3,000 won, cap >= 1,000억). Every event counts, also repeats in one stock.
Buy at D's close. Sell on the next traded session: OPEN = its open; CLOSE = its close; T10 = +10% over the buy price if the high reaches it (open if it
gaps above), else its close. 0.5% cost. A halt after D is kept: the sale is the first session after it.
Kinds: LIMIT = closed at the upper limit (>= +29% and close = high), hard to buy for real, shown only; FREE = the rest, JUDGED.
JUDGED (3): FREE x OPEN / CLOSE / T10. PASS = mean net > 0 in BOTH 2020-04..2022-07 and 2022-08..2026-11 and 2022-26 week-block p < .05/3
(research) or <= .019 (owner). Shown: share of next sessions whose high reaches +10%, whose close is +10%, the worst cases, new listings
(at most 20 sessions old), and the next-day table by size of the rise. Buying at the close assumes a fill at the closing price (a little optimistic)."""
import json,os
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import mean,median
from .exploratory_albatross import block_p
from .exploratory_breakout import COST
from .exploratory_fair import common_share,LIQ
from .weekly import week_end

LOW,HIGH=.20,.305;SELL=("open","close","t10");YOUNG=20

def trade(buy,x):
    net=lambda p:p/buy*(1-COST)-1;tp=buy*1.10
    return dict(open=net(x["open"]),close=net(x["close"]),t10=net(x["open"] if x["open"]>=tp else tp if x["high"]>=tp else x["close"]))

def collect(rows,calendar,names,first,last,gate):
    pos={d:i for i,d in enumerate(calendar)};by=defaultdict(list);out=[];lost=0
    for x in rows:by[x["code"]].append(x)
    for code,s in by.items():
        if not common_share(code,names.get(code)):continue
        s.sort(key=lambda x:x["date"]);listed=pos.get(s[0]["date"],0)>YOUNG
        for i in range(1,len(s)):
            x,d=s[i],str(s[i]["date"])
            if not first<=d<=last:continue
            rise=x["close"]/s[i-1]["close"]-1
            if not LOW<=rise<=HIGH or x["turnover"]<LIQ or(code,d) not in gate:continue
            if i+1>=len(s):lost+=1;continue
            n=s[i+1];out.append(dict(code=code,name=names.get(code),date=d,week=str(week_end(x["date"])),rise=rise,limit=rise>=.29 and x["close"]>=x["high"],
                young=listed and i<YOUNG,halted=pos[n["date"]]-pos[x["date"]]>1,up=n["high"]/x["close"]-1,down=n["low"]/x["close"]-1,**trade(x["close"],n)))
    return out,lost

def describe(v):
    if len(v)<20:return dict(n=len(v))
    out=dict(n=len(v),weeks=len({r["week"] for r in v}),halted=mean(r["halted"] for r in v),high10=mean(r["up"]>=.10 for r in v),close10=mean((1+r["close"])/(1-COST)>=1.10 for r in v),
        low10=mean(r["down"]<=-.10 for r in v))
    for k in SELL:
        x=sorted(r[k] for r in v);g=[a for a in x if a>0];l=[a for a in x if a<=0]
        out[k]=dict(mean=mean(x),median=median(x),win=len(g)/len(x),gain=mean(g) if g else None,loss=mean(l) if l else None,p5=x[int(.05*(len(x)-1))],worst=x[0],best=x[-1],p=block_p([(r["week"],r[k]) for r in v]))
    return out

def save(per,got):
    v,lost=got;free=[r for r in v if not r["limit"]]
    res=dict(FREE=describe(free),LIMIT=describe([r for r in v if r["limit"]]),YOUNG_FREE=describe([r for r in free if r["young"]]),
        RISE_20_25=describe([r for r in free if r["rise"]<.25]),RISE_25_30=describe([r for r in free if r["rise"]>=.25]),
        BY_YEAR={y:describe([r for r in free if r["date"][:4]==y]) for y in sorted({r["date"][:4] for r in free})})
    Path(f"research/status/exploratory_close_bet_{per}.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",requested_by="owner",
        period=per,no_later_session=lost,results=res,warning="Fill at the closing price is assumed. Not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    print(per,json.dumps(res))

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load
    if os.environ.get("PERIOD")!="2":
        a=window_loader()();save("2020-22",collect(a[0],a[1],a[2],"2020-04-01",SIGNAL_END,flt.GATE));del a
    if os.environ.get("PERIOD")!="1":
        flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
        b=ev.load();save("2022-26",collect(b[0],b[1],b[2],"2022-08-01","2026-11-30",flt.GATE))
if __name__=="__main__":main()
