"""DESCRIPTIVE, no pass/fail. Owner, 2027-01-02: "이란이랑 미국이전쟁났어 ... 저번 전쟁 났을 때 올라왔던 종목들이 있을 거야. 유가가 오르니까".
For each 2026 outbreak: what every liquid common share (signal-day close >= 3,000 won, cap >= 100bn won, house liquidity) did from the last close BEFORE the news,
split into the opening gap (nobody could buy it) and what was left for someone buying the next session's open, plus the house trade from that open
(+20% target, weekly-close -10%, 30 sessions). Raw prices; stocks with a price break are dropped. Two or three events are far too few to prove anything."""
import json
from bisect import bisect_right
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import mean,median
from .exploratory_breakout import simulate
from .exploratory_fair import common_share,features,LIQ

EVENTS={"2026-02-28":date(2026,2,27),"2026-07-07":date(2026,7,7),"2026-07-11":date(2026,7,10)}
GROUPS={"석유 유통":("흥구석유","중앙에너비스","한국석유","극동유화"),"정유":("S-Oil","SK이노베이션","GS"),"가스":("대성에너지","한국가스공사","지에스이","경동도시가스","SK가스","E1"),
    "해운":("HMM","흥아해운","STX그린로지스","팬오션","대한해운","KSS해운"),"방산":("한화시스템","LIG넥스원","LIG디펜스앤에어로스페이스","한화에어로스페이스","현대로템","풍산","빅텍","스페코","퍼스텍"),"항공":("대한항공","제주항공","진에어","티웨이항공")}

def measure(s,day,calendar,pos):
    """s: one stock's rows in date order. Uses nothing after `day` for eligibility. None when it cannot be measured."""
    k=bisect_right([x["date"] for x in s],day)-1
    if k<0 or s[k]["date"]!=day or k+1>=len(s) or pos[s[k+1]["date"]]!=pos[day]+1:return None
    w=s[k:k+31];c=[x["close"] for x in w]
    if any(a<=0 or not .65<=b/a<=1.35 for a,b in zip(c,c[1:])) or w[1]["open"]<=0:return None
    o=w[1]["open"];at=lambda n:c[min(n,len(c)-1)];t=simulate(s,k+1,o,("weekly",.10),pos,calendar)
    return dict(gap=o/c[0]-1,day1=c[1]/c[0]-1,d5=at(5)/c[0]-1,d20=at(20)/c[0]-1,open_d1=c[1]/o-1,open_d5=at(5)/o-1,open_d20=at(20)/o-1,peak20=max(x["high"] for x in w[1:21])/o-1,
        trade=t.get("net"),turn=mean(x["turnover"] for x in w[1:6])/1e8)

def eligible(s,day):
    p=[x for x in s if x["date"]<=day]
    if not p or p[-1]["date"]!=day:return False
    f=features(p,len(p));sh=p[-1].get("listed_shares");c=p[-1]["close"]
    return bool(f and f["turn"]>=LIQ and c>=3000 and sh and c*float(sh)>=1e11)

KEYS=("gap","day1","d5","d20","open_d1","open_d5","open_d20","peak20","trade")
def middle(v):return {k:median(x[k] for x in v if x[k] is not None) for k in KEYS if any(x[k] is not None for x in v)} if v else {}

def main():
    from .live_scan import load_recent
    from .weekly import weekly,last_completed
    rows,calendar,names,asof,_,_=load_recent(weeks=70);by=defaultdict(list);pos={d:i for i,d in enumerate(calendar)}
    for x in rows:
        for k in("open","high","low","close","turnover"):x[k]=float(x[k])
        by[x["code"]].append(x)
    for v in by.values():v.sort(key=lambda x:x["date"])
    res={};rank={}
    for e,day in EVENTS.items():
        m={c:measure(s,day,calendar,pos) for c,s in by.items() if common_share(c,names.get(c))};m={c:x for c,x in m.items() if x}
        ok={c:x for c,x in m.items() if eligible(by[c],day)};rank[e]=ok
        top=sorted(ok,key=lambda c:-ok[c]["d5"])[:30];group={g:{n:m[c] for c,n in names.items() if n in ns and c in m} for g,ns in GROUPS.items()}
        res[e]=dict(before=str(day),stocks=len(ok),all=middle(list(ok.values())),first_day_top30=middle([ok[c] for c in sorted(ok,key=lambda c:-ok[c]["gap"])[:30]]),
            top30=[dict(name=names[c],**ok[c]) for c in top],groups={g:dict(median=middle(list(v.values())),stocks=v) for g,v in group.items()})
    a,b,c3=EVENTS;best=sorted(rank[a],key=lambda c:-rank[a][c]["d5"])[:30]
    again={e:middle([rank[e][c] for c in best if c in rank[e]]) for e in(b,c3)}
    repeat=[names[c] for c in best if all(c in rank[e] and rank[e][c]["d5"]-res[e]["all"]["d5"]>.05 for e in(b,))]
    bars=weekly(rows,calendar,last_completed(asof));now={}
    for c,n in names.items():
        if not(any(n in g for g in GROUPS.values()) or c in best or n in {x["name"] for x in res[b]["top30"]}) or len(bars.get(c,[]))<61:continue
        w=[x["close"] for x in bars[c]];s=by[c][-1];lo=min(x["low"] for x in bars[c][-26:]);av=lambda k,z=0:mean(w[len(w)-z-k:len(w)-z])
        now[n]=dict(close=w[-1],cap=round(w[-1]*float(s.get("listed_shares") or 0)/1e8),ma5=av(5),ma20=av(20),ma60=av(60),crossed4=av(5)>av(20) and any(av(5,z)<=av(20,z) for z in range(1,5)),from_low26=w[-1]/lo-1,
            vs_before_war=w[-1]/next((x["close"] for x in by[c] if x["date"]==EVENTS[a]),float("nan"))-1,turn_bn=bars[c][-1]["turnover"]/1e9)
    Path("research/status/war_check.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),data_through=str(asof),events=res,first_winners_later=again,repeat_winners=repeat,now=now,
        warning="Descriptive, two or three events, raw prices. Not a recommendation."),ensure_ascii=False,indent=1,default=str)+"\n")
if __name__=="__main__":main()
