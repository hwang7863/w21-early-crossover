"""PRE-REGISTERED (VALIDATION_PROTOCOL 2027-01-01 profit gap). Owner: "새로운 이론을 만들기 ... 너는 할수있는거지". A theory proposed by the researcher;
it does not change the owner's hypothesis. No earlier study compared a company's PROFIT with its PRICE (only "earnings improving" yes/no).
Theory "이익 따라잡기": profit has grown but the price has not followed, so the price may catch up once it turns.
Known at the signal week's close, from DART standalone quarters by available_on (later versions never reach back):
  ttm = operating profit of the latest four consecutive quarters, ttm0 = the four before; growth = ttm/ttm0-1; r52 = 52-week price change;
  cap = raw close x listed shares on the signal day. VALID: ttm > 0, ttm0 > 0, latest quarter ended <= 200 days ago, not a financial or
  holding company (by name; their operating profit is not comparable).
  GAP = VALID, growth >= 20%, r52 <= growth/2, cap <= 10 x ttm, and the latest quarter's operating profit above the same quarter a year before.
JUDGED (3): GAP (parent VALID) | GAP_G = GAP + owner's golden cross week (parent G) | GAP_C = GAP + calm trend (parent C). Nothing tuned.
PASS: mean net > 0 and mean excess > 0 in BOTH 2020-04..2022-07 and 2022-08..2026-11, 2022-26 excess above the parent's, n >= 100 in each window,
and 2022-26 8-week-block p < .05/3 (research) or <= .019 (owner). Sample, entry, exits, cost and owner price rule as exploratory_next_rule.
USABLE for the owner, who buys one stock: PASS and the one-stock account that always takes the largest gap ((1+growth)/(1+r52)) ends above its start
in both windows (median over 26 start weeks), with at most 25% of random-choice histories below the start. Periods were seen before; the DART
multi-account source may carry restated figures. A pass only earns a forward-log rule."""
import json,os,re
from collections import defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import mean,median
from . import exploratory_discovery as dsc
from . import exploratory_known_algos as ka
from . import exploratory_next_rule as nr
from . import exploratory_one_stock as one
from . import exploratory_pick_one as po
from .exploratory_earnings import MAX_STALE_DAYS,quarter_end

JUDGED={"GAP":"VALID","GAP_G":"G","GAP_C":"C"};GROUPS=("ALL","VALID","G","C")+tuple(JUDGED);MIN_N=100;CAP={}
FIN=re.compile("은행|금융|증권|보험|생명|화재|해상|캐피탈|카드|지주|홀딩스|투자|인베스트|벤처|리츠|저축")

def ttm_lookup(records):
    by=defaultdict(list)
    for x in records:by[x["code"],x["scope"]].append(x)
    def look(code,week):
        asof=week.replace("-","")
        for scope in("CFS","OFS"):
            known={}
            for x in by.get((code,scope),()):
                if x["available_on"]>asof or x.get("operating_profit") is None or x.get("currency")!="KRW":continue
                k=x["year"]*4+x["quarter"]-1;v=(x["available_on"],x["receipt"])
                if k not in known or v>known[k][0]:known[k]=(v,float(x["operating_profit"]))
            if not known:continue
            k=max(known)
            if (date.fromisoformat(week)-quarter_end(k//4,k%4+1)).days>MAX_STALE_DAYS or any(k-j not in known for j in range(8)):continue
            q=[known[k-j][1] for j in range(8)];return dict(ttm=sum(q[:4]),ttm0=sum(q[4:]),q=q[0],q0=q[4])
        return None
    return look

def week_features(b,i):
    f=nr.week_features(b,i)
    if f:f["r52"]=b[i]["close"]/b[i-52]["close"]-1
    return f

def build_gate(rows):
    from . import exploratory_filtered as flt
    for x in rows:
        if flt.ok(x):
            k=(x["code"],str(x["date"]));flt.GATE.add(k);CAP[k]=x["close"]*x["listed_shares"]

def tag(r,f,cap):
    """Adds valid, gap and the gap size to a sample row."""
    r["valid"]=bool(f and f["ttm"]>0 and f["ttm0"]>0 and cap and not FIN.search(r.get("name") or ""));r["gap"]=False;r["lag"]=0.
    if r["valid"]:
        g=f["ttm"]/f["ttm0"]-1;r["lag"]=(1+g)/(1+r["r52"]);r["growth"]=g
        r["gap"]=g>=.20 and r["r52"]<=g/2 and cap<=10*f["ttm"] and f["q"]>f["q0"]
    return r

def match(n,r):
    if n=="VALID":return r["valid"]
    if n=="GAP":return r["gap"]
    if n in("GAP_G","GAP_C"):return r["gap"] and nr.match(n[-1],r)
    return nr.match(n,r)

def first_pick(sel):
    """One-stock account that buys the largest gap of each entry day when free."""
    by=defaultdict(list)
    for r in sel:by[r["entry"]].append(r)
    first={d:[max(v,key=lambda r:(r["lag"],r["code"]))] for d,v in by.items()}
    return dict(po.accounts(sorted(by),first),mean_net=mean(v[0]["net"] for v in first.values()),weeks=len(first))

def evaluate(rs,years):
    res={}
    for n in GROUPS:
        sel=[r for r in rs if match(n,r)];x=nr.stats(sel)
        if n in JUDGED and len(sel)>=20:
            x["first_pick"]=first_pick(sel);x["random_account"]={k:v for k,v in one.summarize([(r["entry"],po.ALT[(r["code"],r["entry"])]) for r in sel],years).items() if k in("p5","median","p95","below_start","below_half","double")}
            x["recent"]=[dict(name=r["name"],week=r["week"],net=r["net"]) for r in sorted(sel,key=lambda r:r["week"])[-8:]]
        res[n]=x
    return res

def verdict(a,b):
    out={}
    for n,parent in JUDGED.items():
        x,y=a[n],b[n]
        if min(x["n"],y["n"])<MIN_N:out[n]=dict(research=False,owner=False,usable=False,why="too few",n=[x["n"],y["n"]]);continue
        ok=all(w["mean_net"]>0 and w["mean_excess"]>0 for w in(x,y));beats=y["mean_excess"]>b[parent]["mean_excess"];p=y["p_block8"]
        owner=ok and beats and p<=.019;acc=all(w["first_pick"]["median"]>1 and w["random_account"]["below_start"]<=.25 for w in(x,y))
        out[n]=dict(signs_ok=ok,beats_parent=beats,p=p,research=ok and beats and p<.05/len(JUDGED),owner=owner,usable=owner and acc)
    return out

def save(per,rs,cal,look):
    from bisect import bisect_left
    ka.add_rs(rs);miss=0
    for r in rs:
        cap=CAP.get((r["code"],str(cal[bisect_left(cal,date.fromisoformat(r["entry"]))-1])));f=look(r["code"].split(":")[-1],r["week"]);miss+=f is None;tag(r,f,cap)
    e=sorted(r["entry"] for r in rs);res=evaluate(rs,(date.fromisoformat(e[-1])-date.fromisoformat(e[0])).days/365.25)
    Path(f"research/status/exploratory_profit_gap_{per}.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",
        requested_by="owner",period=per,profit_unknown=miss/len(rs),results=res,warning="Exposed periods; DART figures may be restated. Not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    print(per,miss/len(rs),json.dumps(res,ensure_ascii=False))

def main():
    from . import dart_multi
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    look=ttm_lookup(dart_multi.build(dart_multi.load())[0]);flt.build_gate=build_gate
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=week_features;dsc.simulate=po.simulate
    if os.environ.get("PERIOD")!="2":
        a=window_loader()();save("2020-22",flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END),a[1],look);del a
    if os.environ.get("PERIOD")!="1":
        flt.GATE.clear();CAP.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
        b=ev.load();save("2022-26",flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30"),b[1],look)
if __name__=="__main__":main()
