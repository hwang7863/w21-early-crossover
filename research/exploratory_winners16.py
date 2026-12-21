"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-21): owner "그 18개인 거 공통점이 있지 않아?" -> "응 시험해봐".
Traits seen AFTER the fact in the 16 forward-log entries that closed at +20% (2026-12-14..17), fixed here before any test:
  V2  rebreak_volume >= 2.0   (signal week's turnover / mean of the 10 weeks before; signal_fields.weekly_fields)
  P60 pop >= 0.60             (first rise, signal_fields.pop_settle, as the forward log)
  L   leader: prior 3-week return rank >= 0.8 among current-industry peers (exploratory_leaders.peer_kinds, the same
      definition the forward log uses; industries are today's, applied backwards)
  (daily turnover >= 2bn is always true here: the sample already needs 20-day mean turnover >= 3bn)
Universe and outcomes = exploratory_discovery.sample (every liquid common share, every week; entry next open;
+20% / weekly -10% / 30 sessions; 0.5% cost; excess vs same-day mean). Judged: V2 & P60 & L. Passes only if in BOTH
windows (2020-04..2022-07 and 2022-08..2026-11) n >= 30, mean net > 0, mean excess > 0, week-block p < 0.05.
Each part alone and each pair are reported, not judged."""
import json
from datetime import date,datetime,timezone
from collections import defaultdict
from pathlib import Path
from . import exploratory_discovery as dsc
from .exploratory_combined import stats

COHORTS=["all","V2","P60","L","V2_P60","V2_L","P60_L","V2_P60_L"]

def tags(r,kind):
    return dict(V2=(r.get("rebreak_volume") or 0)>=2.0,P60=(r.get("pop") or 0)>=.60,L=kind=="leader")

def keep(cohort,t):
    return cohort=="all" or all(t[p] for p in cohort.split("_"))

def window(rows,calendar,names,first,last):
    from .weekly import weekly
    from .exploratory_leaders import peer_kinds
    mapping=json.loads(Path("research/status/industry_mapping.json").read_text())
    asof=max(calendar);bars=weekly(rows,calendar,asof)
    info=peer_kinds(rows,calendar,asof,mapping["membership"],bars);del bars
    groups=defaultdict(list)
    for r in dsc.sample(rows,calendar,names,first,last):
        t=tags(r,info(r["code"],date.fromisoformat(r["week"]))["kind"])
        for c in COHORTS:
            if keep(c,t):groups[c].append(r)
    out={c:stats(groups[c]) for c in COHORTS}
    out["recent_judged"]=[dict(name=r["name"],week=r["week"],net=round(r["net"],3)) for r in sorted(groups["V2_P60_L"],key=lambda r:r["week"])[-10:]]
    return out

def main():
    from .unseen_test import window_loader,SIGNAL_END
    from . import exploratory_events as ev
    a=window_loader()();res={"2020-04..2022-07":window(a[0],a[1],a[2],"2020-04-01",SIGNAL_END)};del a
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load();res["2022-08..2026-11"]=window(b[0],b[1],b[2],"2022-08-01","2026-11-30");del b
    ok=lambda s:bool(s.get("n",0)>=30 and s["mean_net"]>0 and s["mean_excess"]>0 and s["p_block"]<.05)
    passes=all(ok(w["V2_P60_L"]) for w in res.values())
    Path("research/status/exploratory_winners16_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered",judged="V2_P60_L",passes=passes,windows=res,
        warning="Traits picked after seeing 16 winners in one week; industries applied backwards. Not a recommendation."),ensure_ascii=False,default=str,indent=1)+"\n")
    for w,v in res.items():print(w,{c:{x:v[c].get(x) for x in ("n","mean_net","mean_excess","p_block")} for c in COHORTS})
    print("passes",passes)
if __name__=="__main__":main()
