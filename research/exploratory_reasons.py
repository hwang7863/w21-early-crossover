"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-21): owner "계속 경우의 수를 생각하고 오르는 종목의 이유를 가져와. 그럼 교집합이
생길 거고 그러한 이유들이 내 가설들과 비슷하거나 말이 된다면 더 깊이 파고들어서 ... 적용해서 성공 확률을 높여라".
Discovery v2 = exploratory_discovery's search (every single quintile range and every pair, n >= 300, ranked by t of mean
excess, top distinct pairs frozen with cut values) with more 'reasons' and the owner's price rule:
  14 price features of exploratory_discovery + earn (1 improving / 0 not / .5 unknown, dart_multi by that Friday)
  + leader (1 leader / .5 middle or unknown / 0 laggard, exploratory_leaders.peer_kinds) + peers8 (median 8-week return
  of the 10 most co-moving liquid stocks, exploratory_theme_wave2.peer_groups).
Sample: exploratory_discovery.sample restricted by exploratory_filtered (signal-day raw close >= 3,000 won and market cap
>= 100bn won). Selection uses 2020-04..2022-07 only; TOP=5 rules frozen. Then two separate checks, each used once:
2022-08..2024-07 and 2024-08..2026-11. A rule passes only if in BOTH checks mean net > 0, mean excess > 0 and week-block
p < 0.05/5. Each frozen rule is labelled with the owner-hypothesis point it resembles (by its features) for reading only.
Caveat: 2022-26 was inspected in earlier studies, though not for these combinations."""
import json
from datetime import date,datetime,timezone
from pathlib import Path
from statistics import median
from . import exploratory_discovery as dsc

FEATURES=dsc.FEATURES+["earn","leader","peers8"];TOP=5
OWNER_POINT={"pop":"② 첫 상승","pullback":"② 가라앉음","above_settle":"② 가라앉은 뒤 위치","from_base":"② 바닥 대비",
  "weeks_since_peak":"③ 잠잠한 기간","rest_depth":"④ 박스 깊이","tight3":"④ 박스 좁음","dryup":"③ 거래 마름","rebreak_volume":"④ 거래대금 폭발",
  "r26":"① 하락 뒤","close_vs_20w":"① 20주선 위치","close_vs_60w":"⑥(다) 큰 흐름","slope_20w":"① 20주선 방향","volatility":"(기계) 조용함",
  "earn":"실적","leader":"⑥(가) 대장","peers8":"③ 테마 흐름"}

def enrich(rows,calendar,names,first,last,look):
    from .weekly import weekly
    from .exploratory_leaders import peer_kinds
    from .exploratory_theme_wave2 import peer_groups
    from .exploratory_owner_earn import earn_of
    mapping=json.loads(Path("research/status/industry_mapping.json").read_text())
    asof=max(calendar);bars=weekly(rows,calendar,asof)
    info=peer_kinds(rows,calendar,asof,mapping["membership"],bars)
    groups,weeks,close=peer_groups(bars);wi={w:k for k,w in enumerate(weeks)};del bars
    out=[]
    for r in dsc.sample(rows,calendar,names,first,last):
        w=date.fromisoformat(r["week"]);k=wi.get(w);p8=0.0
        g=groups.get((r["code"],w))
        if g and k is not None and k>=8:
            w8=weeks[k-8];v=[close[p][w]/close[p][w8]-1 for p in g[1:] if w in close[p] and w8 in close[p]]
            p8=median(v) if len(v)>=5 else 0.0
        e=look(r["code"].split(":")[-1],r["week"].replace("-",""))
        from .exploratory_owner_earn import improving
        r["earn"]=.5 if e is None else (1.0 if improving(e) else 0.0)
        kind=info(r["code"],w)["kind"];r["leader"]=1.0 if kind=="leader" else 0.0 if kind=="laggard" else .5
        r["peers8"]=p8;out.append(r)
    return out

def check(rows,c,cuts):
    h=dsc.evaluate(rows,c["rule"],cuts)
    return h,bool(h.get("n") and h["mean_net"]>0 and h["mean_excess"]>0 and h["p_block"]<.05/TOP)

def main():
    from .unseen_test import window_loader,SIGNAL_END
    from . import exploratory_events as ev, dart_multi
    from .exploratory_earnings import earnings_lookup
    look=earnings_lookup(dart_multi.build(dart_multi.load())[0])
    a=window_loader()();train=enrich(a[0],a[1],a[2],"2020-04-01",SIGNAL_END,look);del a
    dsc.TOP=TOP;cuts,chosen,ncand=dsc.discover(train,FEATURES)
    for c in chosen:
        c["train"]=dsc.evaluate(train,c["rule"],cuts);c["description"]=dsc.describe(c["rule"],cuts)
        c["owner_points"]=[OWNER_POINT[f] for f,_ in c["rule"]]
    base_train=dict(n=len(train));del train
    ev.START,ev.END,ev.LAST=date(2021,6,1),date(2026,11,30),date(2026,11,30)
    b=ev.load()
    c1=enrich(b[0],b[1],b[2],"2022-08-01","2024-07-31",look);c2=enrich(b[0],b[1],b[2],"2024-08-01","2026-11-30",look);del b
    for c in chosen:
        c["check1"],ok1=check(c1,c,cuts);c["check2"],ok2=check(c2,c,cuts);c["passes"]=ok1 and ok2
    Path("research/status/exploratory_reasons_adjusted.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        status="pre_registered_discovery_two_checks",candidates_scored=ncand,train_n=base_train["n"],check1_n=len(c1),check2_n=len(c2),
        alpha=.05/TOP,quintile_cuts=cuts,rules=chosen,
        warning="Selected on 2020-22; each check used once. 2022-26 seen in earlier studies. Owner price rule applied. Not a recommendation."),
        ensure_ascii=False,default=str,indent=1)+"\n")
    for c in chosen:print(c["description"],c["owner_points"],{k:c[k].get("mean_excess") for k in ("train","check1","check2")},c["passes"])
if __name__=="__main__":main()
