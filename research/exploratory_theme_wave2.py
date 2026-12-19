"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-19): owner, "로봇테마가 이주에서 4주전에 떴어 그리고 두주삼주 떨어지고 다시
뜨는거지 그런테마속에서 찾는거는?" — a theme's second wave. No named-theme history exists, so a stock's theme = itself plus
its 10 most co-moving liquid stocks (weekly-return correlation over the previous 26 weeks, refreshed every 13 weeks,
past data only; the same construction as exploratory_theme_quiet). Theme index = equal-weight weekly index of that group.
Week i (all on the theme index unless said):
  first wave : peak week p is i-3 or i-4 (so 2-3 weeks of falling after it), and index(p) >= 15% above the lowest index
               of weeks p-4..p-1
  dip        : index(i-1) <= 95% of index(p)
  second wave: index(i) >= 105% of index(i-1)
  stock      : the stock itself rose >= 5% in week i with more turnover than week i-1
Judged: wave2 (all four). Reported only: wave2 without the stock condition. Entry next open; outcomes =
exploratory_discovery.sample (liquid common shares, +20% / weekly -10% / 30 sessions, excess vs all samples that day).
Pass: BOTH windows n >= 30, mean net > 0, mean excess > 0, week-block p < 0.05. Numbers 15% / 5% / 5% are the
researcher's reading of "떴어 / 떨어지고 / 다시 뜨는", set before any run."""
import json
from collections import defaultdict
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
from . import exploratory_discovery as dsc
from . import exploratory_owner_v3 as v3

RISE=.15;DIP=.05;AGAIN=.05;UP=.05

def peer_groups(bars):
    """{(code, week): [codes in its group incl. itself]}"""
    import numpy as np
    weeks=sorted({x["week"] for b in bars.values() for x in b})
    close={c:{x["week"]:x["close"] for x in b} for c,b in bars.items()}
    turn={c:{x["week"]:x["turnover"] for x in b} for c,b in bars.items()}
    out={}
    for r in range(26,len(weeks),13):
        win=weeks[r-26:r+1]
        codes=[c for c in close if all(w in close[c] for w in win) and sum(turn[c][w] for w in win)/27>=15e9]
        if len(codes)<20:continue
        M=np.array([[close[c][w] for w in win] for c in codes],dtype=float);R=M[:,1:]/M[:,:-1]-1
        C=np.corrcoef(R);np.fill_diagonal(C,-2);C=np.nan_to_num(C,nan=-2)
        for k,c in enumerate(codes):
            g=[c]+[codes[j] for j in np.argsort(-C[k])[:10]]
            for w in weeks[r+1:r+14]:out[(c,w)]=g
    return out,weeks,close

def group_index(g,weeks,close,end_idx,n=10):
    ws=weeks[end_idx-n:end_idx+1];idx=[1.0]
    for a,b in zip(ws,ws[1:]):
        r=[close[c][b]/close[c][a]-1 for c in g if a in close[c] and b in close[c]]
        idx.append(idx[-1]*(1+(sum(r)/len(r) if len(r)>=5 else 0)))
    return idx  # idx[-1] = week end_idx

def wave(idx):
    i=len(idx)-1
    for p in (i-3,i-4):
        base=min(idx[p-4:p])
        if idx[p]>=base*(1+RISE) and idx[p]==max(idx[p:i]) and idx[i-1]<=idx[p]*(1-DIP) and idx[i]>=idx[i-1]*(1+AGAIN):return True
    return False

def tags_all(bars):
    groups,weeks,close=peer_groups(bars);wi={w:k for k,w in enumerate(weeks)};out=defaultdict(set)
    for (c,w),g in groups.items():
        k=wi[w]
        if k<10:continue
        if not wave(group_index(g,weeks,close,k)):continue
        out[(c,str(w))].add("wave2_theme_only")
        b=bars[c];j=next((n for n,x in enumerate(b) if x["week"]==w),None)
        if j and b[j]["close"]>=b[j-1]["close"]*(1+UP) and b[j]["turnover"]>b[j-1]["turnover"]:out[(c,str(w))].add("wave2")
    return out

def window(rows,calendar,names,first,last):
    from .weekly import weekly
    tg=tags_all(weekly(rows,calendar,max(calendar)));groups=defaultdict(list)
    for r in dsc.sample(rows,calendar,names,first,last):
        groups["all"].append(r)
        for t in tg.get((r["code"],r["week"]),()):groups[t].append(r)
    out={k:v3.stats(groups[k]) for k in ("all","wave2","wave2_theme_only")}
    out["wave2"]["examples"]=[dict(name=r["name"],week=r["week"],net=round(r["net"],3)) for r in sorted(groups["wave2"],key=lambda r:r["week"])[-15:]]
    return out

def latest_scan(rows,calendar,names):
    from .weekly import weekly
    bars=weekly(rows,calendar,max(calendar));tg=tags_all(bars)
    lw=max(w for _,w in tg) if tg else None
    cut=str(date.fromisoformat(lw)-timedelta(days=14)) if lw else ""
    return dict(latest_week=lw,recent=[dict(code=c,name=names.get(c),week=w,tags=sorted(t)) for (c,w),t in sorted(tg.items(),key=lambda x:x[0][1]) if w>=cut])

def main():
    from .unseen_test import window_loader,SIGNAL_END
    from . import exploratory_events as ev
    ev.START,ev.END,ev.LAST=date(2025,6,1),date.today(),date.today()
    b=ev.load(adjusted=False);latest=latest_scan(b[0],b[1],b[2]);del b
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();res={"2022-08..2026-11":window(b[0],b[1],b[2],"2022-08-01","2026-11-30")};del b
    a=window_loader()();res["2020-04..2022-07"]=window(a[0],a[1],a[2],"2020-04-01",SIGNAL_END);del a
    ok=lambda s:bool(s.get("n",0)>=30 and s["mean_net"]>0 and s["mean_excess"]>0 and s["p_block"]<.05)
    passes=all(ok(w["wave2"]) for w in res.values())
    Path("research/status/exploratory_theme_wave2_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered",judged="wave2",passes=passes,windows=res,latest=latest,
        warning="Theme = co-moving peers, not named themes. Latest signals raw and unproven. Not a recommendation."),ensure_ascii=False,default=str,indent=1)+"\n")
    print(passes,json.dumps({w:{k:{x:v[k].get(x) for x in ("n","mean_net","mean_excess","p_block")} for k in ("all","wave2","wave2_theme_only")} for w,v in res.items()},default=str))
    print(json.dumps(latest,ensure_ascii=False)[:2000])
if __name__=="__main__":main()
