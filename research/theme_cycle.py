"""Theme cycles (owner, 2026-12-21: "어느 기간 동안 테마들이 이어지고 테마가 끝나고 며칠 뒤 다시 올라오고 이런 것도 알아서
계산하고 있니?"). Descriptive only, no test, no rule. For each theme basket (theme_regime.baskets: themes from the owner's
screenshots plus fixed leaders) an equal-weight daily index over about two years (raw prices, daily returns clipped +-30%).
Definitions fixed here: a 'hot day' = the basket's 5-session return >= +8%; a 'wave' = a run of hot days, runs separated by
2 sessions or fewer merged. Per theme: number of waves, wave length (sessions), gap from a wave's end to the next start,
share of waves followed by another within 20 sessions, gain from 5 sessions before a wave to its high, and the state now.
Caution: members are TODAY's theme members applied backwards, so past waves are overstated (they are in the theme
because they rose lately)."""
import json
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
from statistics import median,mean
from .live_scan import load_recent
from .theme_regime import baskets

HOT=.08;MERGE_GAP=2;REVISIT=20

def daily_index(by,codes,calendar):
    idx=[100.0]
    for k in range(1,len(calendar)):
        r=[]
        for c in codes:
            s=by.get(c,{});a=s.get(calendar[k-1]);b=s.get(calendar[k])
            if a and b:r.append(max(-.3,min(.3,b/a-1)))
        idx.append(idx[-1]*(1+(mean(r) if r else 0)))
    return idx

def waves(idx):
    hot=[k>=5 and idx[k]/idx[k-5]-1>=HOT for k in range(len(idx))];runs=[]
    for k,h in enumerate(hot):
        if not h:continue
        if runs and k-runs[-1][1]<=MERGE_GAP+1:runs[-1][1]=k
        else:runs.append([k,k])
    return runs

def describe(idx,runs):
    n=len(idx);gaps=[b[0]-a[1] for a,b in zip(runs,runs[1:])]
    gains=[max(idx[s:e+1])/idx[max(0,s-5)]-1 for s,e in runs]
    now=("파도 중" if runs and runs[-1][1]>=n-3 else f"마지막 파도 끝난 지 {n-1-runs[-1][1]}거래일" if runs else "파도 없음")
    return dict(waves=len(runs),median_wave_sessions=median([e-s+1 for s,e in runs]) if runs else None,
        median_gap_sessions=median(gaps) if gaps else None,revisit_20=round(sum(g<=REVISIT for g in gaps)/len(gaps)*100) if gaps else None,
        median_gain_pct=round(median(gains)*100,1) if gains else None,now=now)

def main():
    rows,calendar,names,asof,counts,quality=load_recent(weeks=105)
    by=defaultdict(dict)
    for x in rows:by[x["code"]][x["date"]]=float(x["close"])
    code_of={v:k for k,v in names.items()};out={}
    for theme,members in baskets().items():
        codes=[code_of[n] for n in members if n in code_of]
        if len(codes)<2:continue
        idx=daily_index(by,codes,calendar);r=waves(idx)
        out[theme]=dict(members=len(codes),**describe(idx,r),recent_waves=[dict(start=str(calendar[s]),end=str(calendar[e]),sessions=e-s+1) for s,e in r[-4:]])
    Path("research/status/theme_cycle.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        data_through=str(asof),first_day=str(calendar[0]),definitions=dict(hot_day="5-session basket return >= 8%",merge_gap=MERGE_GAP,revisit_within=REVISIT),
        themes=out,warning="Descriptive; today's members applied backwards (overstates past waves); raw prices. Not a rule."),ensure_ascii=False,indent=1)+"\n")
    for k,v in out.items():print(k,{x:v[x] for x in v if x!="recent_waves"})
if __name__=="__main__":main()
