"""Owner, 2026-12-21: "너를 만들고 나서 결과론적으로 추천받은 거 모두 추수해 봐 수익이 어떤지". Marks every forward-log
entry that has an entry price to the latest close (raw prices, D1). Per entry: hit20 = a later daily high reached entry
x 1.20 (counted as +19.5% after the 0.5% cost, the same target as the log); otherwise now = last close / entry - 1 - 0.5%.
The weekly stop is NOT applied here (mark-to-market view); the forward log's own outcomes stay the official record.
Groups: each rule, plus 'shown' = rules whose stocks were shown to the owner as candidates (uptrend_rebreak,
breakout_small_calm, breakout_small_near, researcher_theme_list) and owner_pick / owner_reject. Each stock counted once
per group (earliest entry). Nothing here changes a rule."""
import json
from collections import defaultdict
from datetime import datetime,timezone,date
from pathlib import Path
from statistics import mean,median
from .live_scan import load_recent

COST=.005;SHOWN={"uptrend_rebreak","breakout_small_calm","breakout_small_near","researcher_theme_list"}

def mark(entry,bars):
    """bars: daily rows after the entry day inclusive, sorted. Returns (result, hit20, max_up)."""
    if not bars:return None
    hi=max(b["high"] for b in bars);hit=hi>=entry*1.20
    return (.20-COST if hit else bars[-1]["close"]/entry-1-COST),hit,hi/entry-1

def hit_date(entry,bars):
    return next((b["date"] for b in bars if b["high"]>=entry*1.20),None)

def summarize(xs):
    if not xs:return dict(n=0)
    r=[x["result"] for x in xs]
    return dict(n=len(xs),mean_pct=round(mean(r)*100,2),median_pct=round(median(r)*100,2),win_rate=round(sum(v>0 for v in r)/len(r)*100,1),
        hit20=sum(x["hit20"] for x in xs),worst=min(xs,key=lambda x:x["result"])["name"],worst_pct=round(min(r)*100,1))

def stock_table(detail):
    """One line per stock (earliest entry), newest entries first: the owner's per-stock report card."""
    out=[dict(x,rules=sorted(x["rules"]),result_pct=round(x["result"]*100,1)) for x in detail.values()]
    for x in out:x.pop("result",None)
    return sorted(out,key=lambda x:(x["entry_date"],x["result_pct"]),reverse=True)

def main():
    log=json.loads(Path("research/status/forward_log.json").read_text())["entries"]
    rows,calendar,names,asof,counts,quality=load_recent(weeks=10)
    by=defaultdict(list)
    for x in rows:
        by[x["code"]].append(dict(date=str(x["date"]),high=float(x["high"]),close=float(x["close"])))
    for s in by.values():s.sort(key=lambda x:x["date"])
    groups=defaultdict(dict);detail={}
    for e in log.values():
        if not e.get("entry") or not e.get("entry_date"):continue
        m=mark(e["entry"],[b for b in by.get(e["code"],[]) if b["date"]>=e["entry_date"]])
        if not m:continue
        bars=[b for b in by.get(e["code"],[]) if b["date"]>=e["entry_date"]]
        x=dict(name=e["name"],code=e["code"],entry_date=e["entry_date"],entry=e["entry"],result=m[0],hit20=m[1],max_up_pct=round(m[2]*100,1),
            hit20_date=hit_date(e["entry"],bars),last_close=bars[-1]["close"],target_price=round(e["entry"]*1.20))
        detail.setdefault(e["code"],dict(x,rules=set()))["rules"].add(e["rule"])
        if x["entry_date"]<detail[e["code"]]["entry_date"]:detail[e["code"]].update(x)
        tags=[e["rule"]]+(["shown"] if e["rule"] in SHOWN else [])
        for t in tags:
            old=groups[t].get(e["code"])
            if old is None or x["entry_date"]<old["entry_date"]:groups[t][e["code"]]=x
    allx={}
    for t,v in groups.items():
        for c,x in v.items():
            if c not in allx or x["entry_date"]<allx[c]["entry_date"]:allx[c]=x
    out=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),data_through=str(asof),
        groups={t:summarize(list(v.values())) for t,v in sorted(groups.items())},all_stocks=summarize(list(allx.values())),
        shown_detail=sorted([dict(x,result_pct=round(x["result"]*100,1)) for x in groups["shown"].values()],key=lambda x:-x["result"]),
        owner_detail={t:sorted([dict(x,result_pct=round(x["result"]*100,1)) for x in groups[t].values()],key=lambda x:-x["result"]) for t in ("owner_pick","owner_reject")},
        stock_detail=stock_table(detail),
        warning="Mark-to-market, raw prices, weekly stop not applied, entries only since 2026-12; early weeks favour winners. Not proof.")
    Path("research/status/forward_mark.json").write_text(json.dumps(out,ensure_ascii=False,indent=1,default=str)+"\n")
    print(json.dumps(out["groups"],ensure_ascii=False));print(out["all_stocks"])
if __name__=="__main__":main()
