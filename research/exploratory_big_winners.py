"""DESCRIPTIVE (VALIDATION_PROTOCOL 2026-12-29 big winners), no pass/fail and no rule chosen. Owner: "11월이나 12월에 찾아야 돼 ... 1월부터 3월까지 ... 팍 뜨는
게 있거든. 200-300% 그런 종목도 한번 유심히 찾아봐" (example 한라캐스트).
Base day = last session before each quarter (known information ends there). Stocks: common shares, raw close >= 3,000 won and cap >= 1,000억 that day,
20-session mean turnover >= 3억 (low on purpose: sleepers count), >= 60 sessions of history. Buy the quarter's first open.
Outcome inside the quarter: peak = highest high / buy - 1; end = last close / buy - 1. BIG2 = peak >= +100%, BIG3 = peak >= +200%.
Questions: (1) how many reach BIG2/BIG3, and is January-March special against the other quarters; (2) for each trait seen on the base day, the BIG2 rate
of the top and bottom fifth (ranked within the same base day) AND the median end result of the same fifth, because a trait that finds big winners can also
find big losers; (3) the owner's shape. Traits: r20, r60, from_low (over the 120-session low), off_high (under the 120-session high), vol (60-session
volatility), burst (largest turnover of the last 20 sessions / median of the 100 before), dry (20-session / 100-session mean turnover), cap, price, age.
OWNER = in the last 120 sessions a rise >= 50% from a low to a later high, then >= 30% of the rise given back, and the 25-session line crossed above both
the 50- and 100-session lines within the last 20 sessions. HALLA = age <= 250 sessions, off_high >= 20%, burst >= 5 (from the owner's one example: seen after the fact).
Stable = the same direction in base days before and after 2023. A stock with a one-session close jump above +31% or below -31% in the quarter is dropped as a price-basis break."""
import json,os
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import mean,median,pstdev
from .exploratory_fair import common_share

TRAITS=("r20","r60","from_low","off_high","vol","burst","dry","cap","price","age");MIN_TURN=3e8;CAPS={}

def quarter(d):return d.year,(d.month-1)//3

def bases(calendar):
    """[(base day, [sessions of the next quarter])] for complete quarters."""
    g=defaultdict(list)
    for d in calendar:g[quarter(d)].append(d)
    ks=sorted(g);return [(g[a][-1],g[b]) for a,b in zip(ks,ks[1:]) if len(g[b])>=50]

def traits(s,i):
    """Known at the close of s[i]; None when the history is short."""
    if i<60:return None
    c=[x["close"] for x in s[max(0,i-120):i+1]];t=[x["turnover"] for x in s[max(0,i-119):i+1]];w=s[max(0,i-119):i+1];hi=max(x["high"] for x in w);lo=min(x["low"] for x in w)
    if mean(t[-20:])<MIN_TURN:return None
    ma=lambda n,k=0:mean(c[len(c)-n-k:len(c)-k]) if len(c)>=n+k else None
    above=lambda k:(lambda a,b,d:None if None in(a,b,d) else a>max(b,d))(ma(25,k),ma(50,k),ma(100,k))
    cross=bool(above(0)) and above(20) is False
    best=0;low=w[0]["low"];top=None
    for x in w:
        if x["high"]/low-1>best:best=x["high"]/low-1;top=(low,x["high"])
        low=min(low,x["low"])
    back=(top[1]-c[-1])/(top[1]-top[0]) if top else 0
    r=[b/a-1 for a,b in zip(c[-61:],c[-60:])]
    return dict(r20=c[-1]/c[-21]-1,r60=c[-1]/c[-61]-1,from_low=c[-1]/lo-1,off_high=1-c[-1]/hi,vol=pstdev(r),burst=max(t[-20:])/max(1,median(t[:-20])),dry=mean(t[-20:])/mean(t),
        age=i+1,cross=cross,first_rise=best,given_back=back,owner=cross and best>=.5 and back>=.30)

def collect(rows,calendar,names,first=date(1900,1,1)):
    """Base days from `first` on. A stock already trading in the first five loaded sessions has an unknown listing date: age 9999."""
    by=defaultdict(list);out=[];broken=0;old=calendar[min(5,len(calendar)-1)]
    for x in rows:by[x["code"]].append(x)
    bs=[x for x in bases(calendar) if x[0]>=first]
    for code,s in by.items():
        if not common_share(code,names.get(code)):continue
        s.sort(key=lambda x:x["date"]);ix={x["date"]:k for k,x in enumerate(s)}
        for base,days in bs:
            cap=CAPS.get((code,str(base)))
            if not cap or base not in ix or days[0] not in ix:continue
            i=ix[base];f=traits(s,i)
            if not f:continue
            if s[0]["date"]<=old:f["age"]=9999
            q=[x for x in s[i+1:i+1+len(days)] if x["date"]<=days[-1]]
            if any(not .69<=b["close"]/a["close"]<=1.31 for a,b in zip(s[i:i+len(q)],q)):broken+=1;continue
            o=q[0]["open"];p=max(range(len(q)),key=lambda k:q[k]["high"])
            out.append(dict(f,code=code,name=names.get(code),base=str(base),q=quarter(days[0])[1]+1,cap=cap[1],price=cap[0],peak=q[p]["high"]/o-1,peak_on=str(q[p]["date"]),end=q[-1]["close"]/o-1,
                low_first=min(x["low"] for x in q[:p+1])/o-1))
    return out,broken

def rates(v):
    if not v:return dict(n=0)
    return dict(n=len(v),big2=mean(r["peak"]>=1 for r in v),big3=mean(r["peak"]>=2 for r in v),peak30=mean(r["peak"]>=.3 for r in v),end_mean=mean(r["end"] for r in v),end_median=median(r["end"] for r in v),lost30=mean(r["end"]<=-.3 for r in v))

def fifths(v,t):
    """(bottom fifth, top fifth) ranked within each base day."""
    g=defaultdict(list);lo=[];hi=[]
    for r in v:g[r["base"]].append(r)
    for x in g.values():x.sort(key=lambda r:r[t]);k=len(x)//5;lo+=x[:k];hi+=x[len(x)-k:]
    return lo,hi

def summary(v):
    out=dict(all=rates(v),by_quarter={f"Q{q}":rates([r for r in v if r["q"]==q]) for q in(1,2,3,4)},by_base={b:rates([r for r in v if r["base"]==b]) for b in sorted({r["base"] for r in v})})
    for k,z in(("q1",[r for r in v if r["q"]==1]),("all_quarters",v)):
        d={t:dict(bottom=rates(a),top=rates(b)) for t in TRAITS for a,b in [fifths(z,t)]}
        d["OWNER"]=rates([r for r in z if r["owner"]]);d["CROSS"]=rates([r for r in z if r["cross"]]);d["HALLA"]=rates([r for r in z if r["age"]<=250 and r["off_high"]>=.2 and r["burst"]>=5]);out[k]=d
    keep=("name","code","base","peak","peak_on","end","low_first","cap","price","age","r20","r60","from_low","off_high","vol","burst","dry","cross","owner")
    out["winners_q1"]=[{k:r[k] for k in keep} for r in sorted((r for r in v if r["q"]==1 and r["peak"]>=1),key=lambda r:-r["peak"])];return out

def save(per,got):
    v,broken=got;Path(f"research/status/exploratory_big_winners_{per}.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="descriptive",requested_by="owner",period=per,
        dropped_price_break=broken,results=summary(v),warning="Peaks are the best possible sale, not an achievable result. Descriptive, exposed periods. Not a recommendation."),ensure_ascii=False,indent=1)+"\n");print(per,len(v),broken)

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader
    ok=flt.ok
    def gate(rows):
        for x in rows:
            if x["date"].month%3==0 and x["date"].day>=20 and ok(x):
                k=(x["code"],str(x["date"]));CAPS.setdefault(k,(x["close"],x["close"]*x["listed_shares"]));flt.GATE.add(k)  # raw values, first call wins
    flt.build_gate=gate;pa.apply_factors=flt.apply_factors;ev.load=flt.load
    if os.environ.get("PERIOD")!="2":
        a=window_loader()();save("2019-22",collect([x for x in a[0] if x["date"]<=date(2022,9,30)],[d for d in a[1] if d<=date(2022,9,30)],a[2]));del a
    if os.environ.get("PERIOD")!="1":
        CAPS.clear();flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,12,24),date(2026,12,24)
        b=ev.load();save("2022-26",collect(b[0],[d for d in b[1] if d<=date(2026,12,24)],b[2],date(2022,9,1)))
if __name__=="__main__":main()
