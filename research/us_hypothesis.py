"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-29 US). Owner: "이런것을 미국주식에도 대입가능해?" then "가설만해봐" - test only, no US picks.
The rules are the frozen Korean ones, nothing re-tuned: CG calm golden cross, G owner's golden cross, HW520; ALL = every sampled stock-week.
Data: a local folder of free end-of-day files (Stooq layout: <TICKER>,<PER>,<DATE>,<TIME>,<OPEN>,<HIGH>,<LOW>,<CLOSE>,<VOL>,<OPENINT>), personal
use only: raw prices never enter the repository. Prices are split- and dividend-adjusted.
Sample: NYSE, Nasdaq, NYSE American common shares (no ETF folders; no preferred, warrant, right or unit tickers), adjusted close >= $2 and
20-session mean dollar turnover >= $5m (stands in for the owner's 3,000 won / 100bn won rule: there is no share count in the data).
Entry next session's open, +20% / weekly close -10% / 30 sessions, 0.5% cost. Windows by signal week: 2014-2019 and 2020-01..2026-11.
JUDGED (3): CG, G, HW520. PASS = mean net > 0 and mean excess (over all samples entering the same day) > 0 in BOTH windows, and over both
windows together an 8-week-block p < .05/3 (research) or <= .019 (owner). The one-stock account (1,000 random histories) is shown, not judged.
Shown as well: mean with single trades capped at +100% (bad ticks), and CG with the calm cut moved to the US sample's own percentile.
LIMITS: files of today's listings hold few dead companies, so every mean net is too high; excess suffers less because ALL shares the bias.
The $2 floor uses adjusted prices. A pass is evidence for the idea, not a US recommendation."""
import json,os,sys
from bisect import bisect_left
from datetime import date,datetime,timezone
from multiprocessing import Pool
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_exit_lines as el
from . import exploratory_known_algos as ka
from . import exploratory_next_rule as nr
from . import exploratory_one_stock as one
from .signal_fields import LOWVOL_CUT,SLOPE_CUT

WINDOWS={"2014-19":("2014-01-01","2019-12-31"),"2020-26":("2020-01-01","2026-11-13")};START="20120601";END="20261228"
JUDGED=("CG","G","HW520");GROUPS=JUDGED+("ALL",);FOLDERS=("nyse stocks","nasdaq stocks","nysemkt stocks");MIN_PRICE=2.0;MIN_TURN=5e6
KEEP=("week","entry","code","net","volatility","slope_20w","golden","w21","r26","rebreak_volume","close","ma10","ma30","ma40","ma40_4","lo52","hi52","high6")
CAL=[];HOUSE={}

def common(path):
    t=path.name.lower().rsplit(".us",1)[0]
    if not t.isalpha():return False   # preferred (-, _), classes with symbols, test tickers
    return not(any("nasdaq" in p for p in path.parts) and len(t)==5 and t[-1] in "wrup")

def files(root):return sorted(p for p in Path(root).rglob("*.us.txt") if any(f in str(p.parent).lower() for f in FOLDERS) and common(p))

def read(path):
    out=[];code="US:"+path.name.lower().rsplit(".us",1)[0].upper()
    for line in path.read_text().splitlines():
        v=line.split(",")
        if len(v)<9 or not v[2].isdigit() or not START<=v[2]<=END:continue
        o,h,l,c,n=map(float,v[4:9])
        if min(o,h,l,c)<=0 or n<=0:continue
        out.append(dict(code=code,date=date(int(v[2][:4]),int(v[2][4:6]),int(v[2][6:])),open=o,high=max(o,h,l,c),low=min(o,h,l,c),close=c,turnover=c*n))
    return out

def make_calendar(paths):
    """Sessions = dates traded by at least 3 of 5 old, liquid names (no single file's gap decides)."""
    from collections import Counter
    n=Counter(x["date"] for p in paths for x in read(p));return sorted(d for d,k in n.items() if k>=min(3,len(paths)))

def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=nr.simulate(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured":HOUSE[(s[k]["code"],str(s[k]["date"]))]=el.trade(s,k,pos,calendar,"house")
    return o

def patch():dsc.week_features=nr.week_features;dsc.simulate=simulate;dsc.common_share=lambda c,n:True;dsc.LIQ=MIN_TURN

def init(cal):CAL[:]=cal;patch()

def work(path):
    rows=[x for x in read(path) if x["date"] in set(CAL)] if CAL else []
    if len(rows)<400:return []
    HOUSE.clear();out=[]
    for r in dsc.sample(rows,CAL,{},WINDOWS["2014-19"][0],WINDOWS["2020-26"][1]):
        if r["close"]<MIN_PRICE:continue
        q={k:r[k] for k in KEEP};q["house"]=HOUSE[(r["code"],r["entry"])][:3];out.append(q)
    return out

def describe(sel,years):
    if len(sel)<20:return dict(n=len(sel))
    net=[r["net"] for r in sel];x=one.summarize([(r["entry"],r["house"]) for r in sel],years);yrs={}
    for r in sel:yrs.setdefault(r["entry"][:4],[]).append(r)
    return dict(n=len(sel),weeks=len({r["week"] for r in sel}),mean_net=mean(net),mean_net_capped=mean(min(v,1.) for v in net),mean_excess=mean(r["excess"] for r in sel),
        win=mean(v>0 for v in net),hit20=mean(v>=.19 for v in net),mean_loss=mean([v for v in net if v<=0] or [0]),worst=min(net),best=max(net),p_block8=nr.block_p(sel),
        by_year={y:dict(n=len(v),net=mean(r["net"] for r in v),excess=mean(r["excess"] for r in v)) for y,v in sorted(yrs.items())},
        account={k:x[k] for k in("p5","median","p95","below_start","fall_median","trades_per_year")})

def evaluate(rs):
    from collections import defaultdict
    ka.add_rs(rs);by=defaultdict(list)
    for r in rs:by[r["entry"]].append(r["net"])
    avg={d:mean(v) for d,v in by.items()}
    for r in rs:r["excess"]=r["net"]-avg[r["entry"]]
    vol=sorted(r["volatility"] for r in rs);rank=lambda x:bisect_left(vol,x)/len(vol)
    pick=dict({g:(lambda r,g=g:nr.match(g,r)) for g in GROUPS},C=lambda r:nr.match("C",r));res={}
    for g,f in pick.items():
        sel=[r for r in rs if f(r)];res[g]={w:describe([r for r in sel if a<=r["week"]<=b],6 if w=="2014-19" else 6.9) for w,(a,b) in WINDOWS.items()}
        res[g]["both"]={k:v for k,v in describe(sel,12.9).items() if k!="by_year"}
    out=dict(stock_weeks=len(rs),stocks=len({r["code"] for r in rs}),calm_cut_percentile_us=rank(LOWVOL_CUT),results=res,house_mismatch=sum(abs(r["house"][0]-r["net"])>1e-9 for r in rs))
    cut=vol[int(.4*(len(vol)-1))];out["cg_us_calmest_40pct"]={w:describe([r for r in rs if r["golden"] and r["volatility"]<=cut and r["slope_20w"]>=SLOPE_CUT and a<=r["week"]<=b],6) for w,(a,b) in WINDOWS.items()}
    out["verdict"]={}
    for g in JUDGED:
        w=[res[g][k] for k in WINDOWS];ok=all(x.get("mean_net",-1)>0 and x.get("mean_excess",-1)>0 for x in w);p=res[g]["both"].get("p_block8",1)
        out["verdict"][g]=dict(both_windows_positive=ok,p=p,research=ok and p<.05/len(JUDGED),owner=ok and p<=.019)
    return out

def main(root):
    fs=files(root);name={p.name.lower():p for p in fs};cal=make_calendar([name[f"{t}.us.txt"] for t in("ibm","ko","ge","jnj","xom","msft") if f"{t}.us.txt" in name][:5])
    print(len(fs),"files",len(cal),"sessions",cal[0],cal[-1],flush=True);rs=[]
    with Pool(os.cpu_count(),init,(cal,)) as pool:
        for n,x in enumerate(pool.imap_unordered(work,fs,chunksize=8)):
            rs+=x
            if n%500==0:print(n,len(rs),flush=True)
    rs.sort(key=lambda r:(r["entry"],r["code"]));d=evaluate(rs)
    d=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_new_market_test",requested_by="owner",files=len(fs),sessions=len(cal),first=str(cal[0]),last=str(cal[-1]),**d,
        warning="Free data of mostly surviving companies: mean net is overstated. Not a US recommendation.")
    Path("research/status/us_hypothesis.json").write_text(json.dumps(d,ensure_ascii=False,indent=1)+"\n");print(json.dumps(d["verdict"]))
if __name__=="__main__":main(sys.argv[1])
