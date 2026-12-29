"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-29 exit lines). Owner: "20% 넘었는데도 불구하고 이거를 더 홀드하냐 안 하냐 항상 이런 딜레마", then
"파는방법시험 고고". Same entries (next open after the signal week), 0.5% cost, 30 sessions and the weekly close -10% stop (sold next open)
for every policy; only what happens after a rise changes:
  house      sell all at +20%
  be10       after a high of +10%, a stop at the entry price; still sells all at +20%
  be10_trail after a high of +10%, no target; stop = the higher of the entry price and 10% under the highest high so far
  ride20     at +20% nothing is sold; from then a stop 10% under the highest high so far
  half20     half sold at +20%, the other half as ride20
A line set by a session's high works from the NEXT session (order inside a day is unknown). Fill = the line, or the open if it gaps below.
Line and target touched in one session: the line counts first.
JUDGED: 4 policies x 2 entry rules (CG calm golden cross, G owner's golden cross) = 8. PASS = in BOTH windows the mean of (policy - house) on the
same entries > 0 AND the one-stock account median (1,000 random histories) > house median, and in 2022-26 the paired 8-week-block p < .05/8
(research) or <= .019 (owner). A pass means better than the house exit, not that the account makes money (that is shown as median > 1).
HW520 and ALL are shown only. 2022-26 and 2020-22 were both seen before. The house exit changes only if the owner decides."""
import json,os,random
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import mean
from . import exploratory_discovery as dsc
from . import exploratory_known_algos as ka
from . import exploratory_next_rule as nr
from . import exploratory_one_stock as one
from .exploratory_breakout import COST,HOLD
from .weekly import week_end

POLICIES=("house","be10","be10_trail","ride20","half20");GROUPS=("CG","G","HW520","ALL");JUDGED=("CG","G");ARM=.10;TRAIL=.10;TARGET=.20;STOP=.10;ALT={}

def trade(s,k,pos,calendar,policy):
    """(net, exit date, sold at the open, sessions, touched +20%) or None when the price path is cut."""
    entry=s[k]["open"];tp=entry*(1+TARGET)/(1-COST);left=1.0;cash=0.;peak=0.;line=None;ridden=False;hit=False
    def armed(j):
        x=s[j];i=pos[x["date"]];nx=calendar[i+1] if i+1<len(calendar) else None
        return (nx is None or week_end(nx)!=week_end(x["date"])) and x["close"]<=entry*(1-STOP)
    def out(j,p,o):return cash+left*p/entry*(1-COST)-1,str(s[j]["date"]),o,j-k,hit
    pend=armed(k)
    for j in range(k,min(k+1+HOLD,len(s))):
        x=s[j]
        if j>k:
            if pos.get(x["date"])!=pos.get(s[j-1]["date"],-9)+1:return None
            sells=policy in("house","be10") or(policy=="half20" and not ridden)
            if pend or(line and x["open"]<=line):return out(j,x["open"],True)
            if sells and x["open"]>=tp:
                hit=True
                if policy!="half20":return out(j,x["open"],True)
                cash+=.5*x["open"]/entry*(1-COST);left=.5;ridden=True
            if line and x["low"]<=line:return out(j,line,False)
            if x["high"]>=tp:
                hit=True
                if policy in("house","be10"):return out(j,tp,False)
                if policy=="half20" and not ridden:cash+=.5*tp/entry*(1-COST);left=.5
                ridden=True
            if j==k+HOLD:return out(j,x["close"],False)
            pend=armed(j)
        peak=max(peak,x["high"])
        if policy=="be10" and peak>=entry*(1+ARM):line=entry
        elif policy=="be10_trail" and peak>=entry*(1+ARM):line=max(entry,peak*(1-TRAIL))
        elif policy in("ride20","half20") and ridden:line=peak*(1-TRAIL)
    return None

def simulate(s,k,entry,stop,pos,calendar,**kw):
    o=nr.simulate(s,k,entry,stop,pos,calendar,**kw)
    if o["status"]=="measured":ALT[(s[k]["code"],str(s[k]["date"]))]={p:trade(s,k,pos,calendar,p) for p in POLICIES}
    return o

def evaluate(sel,years):
    sel=[(r,ALT[(r["code"],r["entry"])]) for r in sel];cut=len(sel);sel=[(r,a) for r,a in sel if all(a[p] for p in POLICIES)];out=dict(n=len(sel),dropped=cut-len(sel))
    if len(sel)<20:return out
    out["house_mismatch"]=sum(abs(a["house"][0]-r["net"])>1e-9 for r,a in sel)
    for p in POLICIES:
        x=one.summarize([(r["entry"],a[p][:3]) for r,a in sel],years);v=[a[p] for _,a in sel];h=[a for a in v if a[4]]
        x.update(sessions=mean(a[3] for a in v),touched20=len(h)/len(v),net_after_touch=mean(a[0] for a in h) if h else None,
            mean_gain=mean([a[0] for a in v if a[0]>0] or [0]),mean_loss=mean([a[0] for a in v if a[0]<=0] or [0]))
        if p!="house":
            d=[dict(week=r["week"],d=a[p][0]-a["house"][0]) for r,a in sel];x.update(mean_diff=mean(q["d"] for q in d),better=mean(q["d"]>1e-9 for q in d),worse=mean(q["d"]<-1e-9 for q in d),p_block8=nr.block_p(d,"d"))
        out[p]=x
    return out

def save(per,rs):
    ka.add_rs(rs);e=sorted(r["entry"] for r in rs);years=(date.fromisoformat(e[-1])-date.fromisoformat(e[0])).days/365.25
    res={g:evaluate([r for r in rs if nr.match(g,r)],years) for g in GROUPS}
    Path(f"research/status/exploratory_exit_lines_{per}.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status="pre_registered_exploratory",
        requested_by="owner",period=per,years=years,judged=JUDGED,results=res,warning="Exposed periods, daily bars, random choice among signals. Not a recommendation."),ensure_ascii=False,indent=1)+"\n")
    print(per,json.dumps(res))

def main():
    from . import exploratory_filtered as flt
    from . import exploratory_events as ev
    from . import price_adjustment as pa
    from .unseen_test import window_loader,SIGNAL_END
    pa.apply_factors=flt.apply_factors;ev.load=flt.load;dsc.week_features=nr.week_features;dsc.simulate=simulate
    if os.environ.get("PERIOD")!="2":
        a=window_loader()();save("2020-22",flt.sample(a[0],a[1],a[2],"2020-04-01",SIGNAL_END));del a
    if os.environ.get("PERIOD")!="1":
        flt.GATE.clear();ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
        b=ev.load();save("2022-26",flt.sample(b[0],b[1],b[2],"2022-08-01","2026-11-30"))
if __name__=="__main__":main()
