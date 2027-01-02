"""Prospective (forward) log of owner/W21 signals from 2026-12-11 on: each signal is written when it first
appears, before its outcome is known, and outcomes are filled in later from new data. Past entries are
never rewritten except to add outcomes. This is the only evidence that is genuinely out of sample.

Rules logged (definitions frozen as of 2026-12-11):
  w21_cross20/21   weekly SMA5 over SMA20 or SMA21 with base reversal (existing W21 signal)
  stack_x10_shape  5w over 10w after a flat bottom with a narrowing 5w/20w gap, sector leader, volume rebound
  breakout_conf    12-session bottom box broken on >=3x turnover, close above the box, entry next sessions at box high x1.10
Weekly rules enter at the next session's open. Exits: +20% target, max 30 sessions, weekly-close -7% and
-10% stops and no stop, cost 0.5%. Raw prices (recent corporate actions not adjusted; flagged by audit only).
Added 2026-12-14 (definition frozen then, signals from the week ending 2026-12-11):
  uptrend_rebreak  owner's main pattern, exactly exploratory_pullback.patterns, with leader / attention / volume
                   rebound / point-in-time earnings class (dart_multi) recorded at the signal.
"""
import json
from datetime import datetime,timezone,timedelta,date
from pathlib import Path
from collections import defaultdict
from .live_scan import load_recent
from .weekly import weekly,signal,week_end,last_completed
from .exploratory_ma_stack import stack_signals
from .exploratory_leaders import volume_rebound,peer_kinds,attention_days,recently_attended
from .exploratory_breakout import triggers,fill,simulate,LIMIT,WINDOW
from .exploratory_user_exits import index_trend,trend_at
from .exploratory_pullback import patterns
from .exploratory_earnings import classify

START="2026-12-11"
STOPS={"t20_nostop":None,"t20_w7":("weekly",.07),"t20_w10":("weekly",.10)}
PATH=Path("research/status/forward_log.json")

def market_caution(by,calendar):
    """Current market state per market (M3: index above a rising 50-session mean; M5: O'Neil uptrend), plus series."""
    from .exploratory_market import market_series
    ms=market_series(by,calendar);out={"_series":ms}
    for m,(days,st,levels) in ms.items():
        last=st[-1]
        out[m]=dict(date=str(days[-1]),M3=last["M3"],M5=last["M5"],caution=not (last["M3"] and last["M5"]))
    return out

def state_on(series,day):
    """Market state at the last session on or before day."""
    from bisect import bisect_right
    days,st,_=series;i=bisect_right(days,day)-1
    return st[i] if i>=0 else None

def add_signal_fields(log,by,calendar,wb,records):
    """Frozen 2026-12-15 extra attributes for new pending entries (no rule uses them)."""
    from .signal_fields import rs_table,weekly_fields,liquidity20,earnings_accel,pop_settle,calm_trend
    todo=[e for e in log["entries"].values() if e.get("status")=="pending" and "rs_pct" not in e or "pop" not in e or "calm_trend" not in e
          or e.get("rule")=="owner_pick" and e.get("pop") is None and e.get("volatility60") is None]  # signal-week data only, so safe after entry
    tables={}
    for e in todo:
        d=date.fromisoformat(e["signal_date"])
        if d not in tables:tables[d]=rs_table(by,calendar,d)
        b=wb.get(e["code"],[])
        w=week_end(d)-timedelta(days=7) if e["rule"]=="breakout_conf" else week_end(d)
        if e["rule"]=="owner_pick" and d<week_end(d):w=week_end(d)-timedelta(days=7)  # mid-week pick: last finished week only (no look-ahead)
        if e["rule"]=="owner_pick":e.pop("pop",None);e.pop("calm_trend",None)
        i=next((k for k,x in enumerate(b) if x["week"]==w),None)
        e["rs_pct"]=tables[d].get(e["code"])
        e.update(weekly_fields(b,i))
        if "pop" not in e:e.update(pop_settle(b,i))
        if "calm_trend" not in e:e.update(calm_trend(by.get(e["code"],[]),d,b,i))
        e["liquidity20"]=liquidity20(by.get(e["code"],[]),d)
        e["earnings_accel"]=earnings_accel(records,e["code"].split(":")[1],d.strftime("%Y%m%d"))

NEW_RULES_START="2026-12-18"
KPI_RULES_START="2026-12-16";KPI_BASE_TURNOVER=10**8.484142658529297;KPI_DAY_RETURN=0.13025210084033612;KPI_CLOSE_VS_BOX=0.07471264367816088
OWNER_PICKS=Path("research/owner_picks.json");THEME_LOG=Path("research/theme_log.json")

def owner_pick_signals(names):
    """Stocks the owner names as candidates, logged with the date he named them; entry next session's open."""
    if not OWNER_PICKS.exists():return []
    byname={v:k for k,v in names.items()};out=[]
    for p in json.loads(OWNER_PICKS.read_text()).get("picks",[]):
        code=byname.get(p["name"])
        if code:out.append(dict(rule="owner_pick",code=code,name=p["name"],signal_date=p["picked_on"],strength=p.get("strength"),note=p.get("note")))
    return out

THEME_PICK=Path("research/status/owner_theme_pick.json")
QUIET_PEAK_START="2026-12-21";QP_VOL=0.022981147348793876;QP_WEEKS=3  # exploratory_reasons frozen cuts
MINERVINI_START="2026-12-21"   # owner 2026-12-22 "응 미너비니 돌파 기록에 넣어줘"; first signals from the week of 2026-12-25

PROFIT_GAP_START="2027-01-01"  # owner 2027-01-01 "응 비교용으로 기록에 넣어줘"; first entries at the open of 2027-01-04

SHARE_SHRINK_START="2027-01-01"  # exploratory_three_ideas SHRINK, passed 2027-01-02; first entries at the open of 2027-01-04

ALL_MIX_START="2027-01-01"  # owner 2027-01-02 "웅" (two exploratory_all_mix combinations, comparison only); first entries at the open of 2027-01-04

def theme_flow(bars,week):
    """code -> median 8-week return of its ten most co-moving stocks at `week`, 0.0 when unknown: peers8 of exploratory_reasons.enrich.
    One difference from the study: the 13-week group refresh is counted from the first loaded week, so the groups can differ slightly."""
    from .exploratory_theme_wave2 import peer_groups
    from statistics import median
    groups,weeks,close=peer_groups(bars);k=weeks.index(week) if week in weeks else -1
    def flow(code):
        g=groups.get((code,week))
        if not g or k<8:return 0.0
        v=[close[p][week]/close[p][weeks[k-8]]-1 for p in g[1:] if week in close[p] and weeks[k-8] in close[p]]
        return median(v) if len(v)>=5 else 0.0
    return flow

def share_change(s):
    """Listed shares at the last session over those 125 sessions earlier (exploratory_three_ideas.shrink), or None."""
    if len(s)<126:return None
    a,b=s[-126].get("listed_shares"),s[-1].get("listed_shares");return float(b)/float(a) if a and b else None

def price_break(s,sessions=253):
    """True if a close moved by more than the 30% daily limit allows in the last year (split, merger, long halt): the raw
    52-week change cannot be trusted then."""
    c=[float(x["close"]) for x in s[-sessions:]]
    return any(a<=0 or not .65<=b/a<=1.35 for a,b in zip(c,c[1:]))

def minervini_signals(bars,by,names,last_week,ctx,profit=None,look=None):
    """Also emits rule 'hw520' for the subset whose 5w line crossed above the 20w line within the last 4 weeks."""
    """exploratory_known_algos TT_BO, unchanged (closest to passing on 2026-12-22, not proven): weekly Minervini trend
    template + close above the previous 6-week high on >= 1.5x turnover, RS >= 70 = 26-week-return percentile within that
    week's liquid common-share universe; owner price rule. Raw (unadjusted) prices, as the rest of the live log."""
    from .exploratory_known_algos import match
    from .exploratory_owner_mix import week_features
    from .exploratory_hw_cross import week_features as cross_features,match as cross_match
    from .exploratory_fair import common_share,features as daily_features,LIQ
    from .exploratory_gc_combo import golden
    from .signal_fields import LOWVOL_CUT,SLOPE_CUT
    if str(last_week)<MINERVINI_START:return []
    pool=[]
    for code,b in bars.items():
        if not b or b[-1]["week"]!=last_week or not common_share(code,names.get(code)):continue
        i=len(b)-1
        if i<64 or any((b[k]["week"]-b[k-1]["week"]).days!=7 for k in range(i-63,i+1)):continue
        s=sorted((x for x in by[code] if x["date"]<=last_week),key=lambda x:x["date"])
        fl=daily_features(s,len(s))
        if not fl or fl["turn"]<LIQ:continue
        f=week_features(b,i)
        if not f:continue
        f["golden"]=golden(b,i);f["volatility"]=fl["vol"];x=cross_features(b,i);f["xa"]=x.get("xa") if x else None
        pool.append((code,s[-1],f))
    v=sorted(pool,key=lambda t:t[2]["r26"]);n=len(v);out=[]
    mix=bool(profit and look and pool and str(last_week)>=ALL_MIX_START);flow=theme_flow(bars,last_week) if mix else None
    for k,(code,last,f) in enumerate(v):
        f["rs"]=100*k/(n-1) if n>1 else 50
        sh=last.get("listed_shares")
        if float(last["close"])<3000 or not sh or float(last["close"])*float(sh)<1e11:continue
        if f["golden"] and f["volatility"]<=LOWVOL_CUT and f["slope_20w"]>=SLOPE_CUT:
            # Added 2026-12-25: exploratory_next_rule CG, unchanged (owner's golden cross week + frozen calm-trend cuts). Passed the
            # per-trade check on exposed data only; first noticed after the fact, so this forward record is its real test.
            out.append(dict(rule="calm_cross",code=code,name=names.get(code),signal_date=str(last_week),volatility60=f["volatility"],
                slope_20w=f["slope_20w"],rs_week=round(f["rs"],1),market_cap_eok=round(float(last["close"])*float(sh)/1e8),**ctx(code,last_week)))
        if profit and str(last_week)>=SHARE_SHRINK_START:  # profit is given only by the live log, so previews and backfills stay as they were
            h=share_change(sorted((x for x in by[code] if x["date"]<=last_week),key=lambda x:x["date"]))
            if h and .85<=h<=.995:
                out.append(dict(rule="share_shrink",code=code,name=names.get(code),signal_date=str(last_week),share_change=h-1,golden=bool(f["golden"]),
                    market_cap_eok=round(float(last["close"])*float(sh)/1e8),**ctx(code,last_week)))
        if profit and str(last_week)>=PROFIT_GAP_START and f["golden"] and not price_break(by[code]):
            # exploratory_profit_gap GAP_G, unchanged (researcher's "이익 따라잡기" + the owner's golden cross week). FAILED its test
            # (2022-26 p .035); logged for comparison only, never shown as a candidate.
            from .exploratory_profit_gap import tag
            b=bars[code];cap=float(last["close"])*float(sh);q=profit(code.split(":")[1],str(last_week))
            x=tag(dict(name=names.get(code),r52=b[-1]["close"]/b[-53]["close"]-1),q,cap)
            if x["gap"]:
                out.append(dict(rule="profit_gap_cross",code=code,name=names.get(code),signal_date=str(last_week),profit_growth=x["growth"],
                    price_change_52w=x["r52"],gap_size=x["lag"],cap_to_profit=cap/q["ttm"],market_cap_eok=round(cap/1e8),**ctx(code,last_week)))
        if mix and flow(code)>0:
            # exploratory_all_mix (2027-01-02), definitions unchanged, both for comparison only. mix_recent_theme_gap = RECENT+THEME+QUIET+GAP
            # (owner standard passed, research standard failed, n 51); mix_cross_earn_theme_calm = GOLD+EARN+THEME+CALM (failed, p .0635).
            from .exploratory_profit_gap import tag
            from .exploratory_owner_earn import improving
            b=bars[code];cap=float(last["close"])*float(sh);e=dict(code=code,name=names.get(code),signal_date=str(last_week),peers8=flow(code),market_cap_eok=round(cap/1e8))
            if f["w21"] and f["weeks_since_peak"]>=3 and not price_break(by[code]):
                q=profit(code.split(":")[1],str(last_week));x=tag(dict(name=names.get(code),r52=b[-1]["close"]/b[-53]["close"]-1),q,cap)
                if x["gap"]:out.append(dict(rule="mix_recent_theme_gap",**e,weeks_since_peak=f["weeks_since_peak"],profit_growth=x["growth"],
                    price_change_52w=x["r52"],cap_to_profit=cap/q["ttm"],**ctx(code,last_week)))
            if f["golden"] and f["volatility"]<=LOWVOL_CUT and f["slope_20w"]>=SLOPE_CUT and improving(look(code.split(":")[1],last_week.strftime("%Y%m%d"))):
                out.append(dict(rule="mix_cross_earn_theme_calm",**e,volatility60=f["volatility"],slope_20w=f["slope_20w"],**ctx(code,last_week)))
        if cross_match("XA_BO",f):
            # Owner 2026-12-22 "응 비교용으로 기록에 넣어줘": exploratory_hw_cross XA_BO (5w through max(10w,20w,120w) this week +
            # 6-week-high breakout on >= 1.5x turnover). Failed both standards; logged for comparison with HW520.
            out.append(dict(rule="hw_cross_bo",code=code,name=names.get(code),signal_date=str(last_week),rebreak_volume=f["rebreak_volume"],
                high6=f["high6"],market_cap_eok=round(float(last["close"])*float(sh)/1e8),**ctx(code,last_week)))
        if not match("TT_BO",f):continue
        e=dict(code=code,name=names.get(code),signal_date=str(last_week),rs_week=round(f["rs"],1),w21_cross4=bool(f["w21"]),
            rebreak_volume=f["rebreak_volume"],high6=f["high6"],market_cap_eok=round(float(last["close"])*float(sh)/1e8),**ctx(code,last_week))
        out.append(dict(rule="minervini_breakout",**e))
        # HW520 (owner named it 2026-12-22 "HW520으로 하자"): Minervini breakout + 5w line crossed above the 20w line within
        # the last 4 weeks (exploratory_owner_mix frozen rule TT_BO + W21; not passed, tracked forward).
        if f["w21"]:out.append(dict(rule="hw520",**e))
    return out

def owner_reject_signals(names):
    """Stocks the owner turned down (owner_picks.json rejections), logged like picks: entry next session's open after the
    day he said it. Added 2026-12-21 at the owner's request, to compare his filter with his picks."""
    if not OWNER_PICKS.exists():return []
    byname={v:k for k,v in names.items()};out=[]
    for p in json.loads(OWNER_PICKS.read_text()).get("rejections",[]):
        code=byname.get(p["name"])
        if code:out.append(dict(rule="owner_reject",code=code,name=p["name"],signal_date=p["rejected_on"],note=p.get("owner_words")))
    return out

def theme_list_signals(names):
    """The researcher's weekly theme + hypothesis short list (owner_theme_pick.json short_list), added 2026-12-21 at the
    owner's request. signal_date = the later of the list's week and the KST date the list was made, so the entry (next
    session's open) is never before the list existed."""
    if not THEME_PICK.exists():return []
    d=json.loads(THEME_PICK.read_text())
    made=(datetime.fromisoformat(d["checked_at_utc"])+timedelta(hours=9)).date()
    sd=str(max(date.fromisoformat(d["week"]),made))
    return [dict(rule="researcher_theme_list",code=r["code"],name=r["name"],signal_date=sd,theme=r.get("theme"),
                 cross=r.get("cross"),owner_points=r.get("owner_points"),gap5_pct=r.get("gap5_pct"),list_week=d["week"])
            for r in d.get("short_list",[]) if r.get("code")]

def named_theme(name,day,days=30):
    """Named themes (owner screenshots) that listed this stock within `days` before day."""
    if not THEME_LOG.exists():return []
    out=[]
    for d in json.loads(THEME_LOG.read_text()).get("days",[]):
        if timedelta(0)<=date.fromisoformat(str(day))-date.fromisoformat(d["date"])<=timedelta(days=days):
            out+=[t["theme"] for t in d["themes"] if any(st[0]==name for st in t["stocks"])]
    return out

def key(e):return f'{e["rule"]}|{e["code"]}|{e["signal_date"]}'

def new_signals(rows,calendar,names,membership,start=START,look=None,profit=None):
    asof=calendar[-1]
    last_week=last_completed(asof)
    bars=weekly(rows,calendar,last_week)
    info=peer_kinds(rows,calendar,last_week,membership,bars)
    attention=attention_days(rows);trend=index_trend(rows,calendar)
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    out=[]
    for code,b in bars.items():
        if not b or b[-1]["week"]!=last_week:continue
        ctx=lambda w:dict(kind=info(code,w)["kind"],attention=recently_attended(attention.get(code,[]),calendar,w),
            volume_rebound=volume_rebound(b,w),**trend_at(trend,code.split(":")[0],w))
        if str(last_week)>=start:
            for medium in (20,21):
                s=signal(b,medium)
                if s and s["phase"]=="cross" and s["base_reversal"]:
                    out.append(dict(rule=f"w21_cross{medium}",code=code,name=names.get(code),signal_date=str(last_week),medium=medium,
                        drawdown=s["drawdown"],rebound=s["rebound"],**ctx(last_week)))
            for w,t,x in stack_signals(b,first=str(last_week)):
                if t=="x10" and x["flat_base"] and x["narrowing"]:
                    c=ctx(w)
                    if c["kind"]=="leader" and c["volume_rebound"]:
                        out.append(dict(rule="stack_x10_shape",code=code,name=names.get(code),signal_date=str(w),**x,**c))
        for i,pname,inf in patterns(b):
            w=b[i]["week"]
            if pname!="uptrend_rebreak" or str(w)<start:continue
            f=look(code.split(":")[1],w.strftime("%Y%m%d")) if look else None
            out.append(dict(rule="uptrend_rebreak",code=code,name=names.get(code),signal_date=str(w),**inf,**ctx(w),
                earnings=classify(f) if look else None))
        # Added 2026-12-16 (definitions frozen then, signals from the week ending 2026-12-18): the owner's
        # rise-settle-reignite and quiet-after-rise as tested in exploratory_reignite / exploratory_theme_quiet.
        from .exploratory_reignite import check as reignite_check
        from .exploratory_theme_quiet import quiet_check
        for i in range(26,len(b)):
            w=b[i]["week"]
            if str(w)<NEW_RULES_START or any((b[k]["week"]-b[k-1]["week"]).days!=7 for k in range(i-25,i+1)):continue
            for rname,fn in (("rise_settle_reignite",reignite_check),("quiet_after_rise",quiet_check)):
                x=fn(b,i)
                if x:out.append(dict(rule=rname,code=code,name=names.get(code),signal_date=str(w),**x,**ctx(w)))
    # Added 2026-12-21 (exploratory_reasons: the one frozen rule that passed both checks): calm stock whose 26-week peak
    # is 3+ weeks old, with the owner's price rule. Cuts frozen from the 2020-22 selection. Signals from the week of 2026-12-25.
    from .exploratory_discovery import week_features
    from .exploratory_fair import common_share,features as daily_features,LIQ
    for code,b in bars.items():
        if str(last_week)<QUIET_PEAK_START or not b or b[-1]["week"]!=last_week or not common_share(code,names.get(code)):continue
        s=sorted((x for x in by[code] if x["date"]<=last_week),key=lambda x:x["date"])
        fl=daily_features(s,len(s));i=len(b)-1
        if not fl or fl["turn"]<LIQ or fl["vol"]>QP_VOL or i<64:continue
        if any((b[k]["week"]-b[k-1]["week"]).days!=7 for k in range(i-63,i+1)):continue
        f=week_features(b,i);last=s[-1];sh=last.get("listed_shares")
        if not f or f["weeks_since_peak"]<QP_WEEKS or float(last["close"])<3000 or not sh or float(last["close"])*float(sh)<1e11:continue
        out.append(dict(rule="quiet_peak_calm",code=code,name=names.get(code),signal_date=str(last_week),volatility60=fl["vol"],
            weeks_since_peak=f["weeks_since_peak"],market_cap_eok=round(float(last["close"])*float(sh)/1e8),**ctx(last_week)))
    ctx_of=lambda code,w:dict(kind=info(code,w)["kind"],attention=recently_attended(attention.get(code,[]),calendar,w),
        volume_rebound=volume_rebound(bars[code],w),**trend_at(trend,code.split(":")[0],w))
    out+=minervini_signals(bars,by,names,last_week,ctx_of,profit,look)
    for code,series in by.items():
        series.sort(key=lambda x:x["date"])
        for trig in triggers(series,first=start):
            if not trig["closed_above"]:continue
            day=series[trig["index"]]["date"]
            out.append(dict(rule="breakout_conf",code=code,name=names.get(code),signal_date=str(day),box_high=trig["box_high"],
                surge=trig["surge"],limit=trig["box_high"]*LIMIT,**{k:v for k,v in ctx(week_end(day)-timedelta(days=7)).items()}))
            # Added 2026-12-16 (exploratory_kpi_like holdout passes, cuts frozen from the 2020-22 discovery): quiet small
            # breakouts, entry next session's open. Signals from 2026-12-16 (that day's data not yet collected when frozen).
            if str(day)>=KPI_RULES_START:
                t=trig["index"];base=sum(x["turnover"] for x in series[t-20:t])/20;prev=series[t-1]["close"]
                if base<=KPI_BASE_TURNOVER and prev>0:
                    dr=series[t]["close"]/prev-1;cb=series[t]["close"]/trig["box_high"]-1
                    for rname,ok in (("breakout_small_calm",dr<=KPI_DAY_RETURN),("breakout_small_near",cb<=KPI_CLOSE_VS_BOX)):
                        if ok:out.append(dict(rule=rname,code=code,name=names.get(code),signal_date=str(day),box_high=trig["box_high"],
                            surge=trig["surge"],day_return=dr,close_vs_box=cb,base_turnover=base))
    return out

def update_outcome(e,series,calendar,pos):
    idx={str(x["date"]):i for i,x in enumerate(series)}
    if e["rule"]=="breakout_conf":
        t=idx.get(e["signal_date"])
        if t is None:return
        k,entry=fill(series,t+1,e["limit"])
        if k is None:
            if len(series)-(t+1)>=WINDOW:e["status"]="not_filled"
            return
    else:
        later=[i for i,x in enumerate(series) if str(x["date"])>e["signal_date"]]
        if not later:return
        k=later[0];entry=series[k]["open"]
    e["entry_date"]=str(series[k]["date"]);e["entry"]=entry
    e["outcomes"]={n:simulate(series,k,entry,s,pos,calendar) for n,s in STOPS.items()}
    e["status"]="closed" if all(o["status"]=="measured" for o in e["outcomes"].values()) else "open"

def main():
    log=json.loads(PATH.read_text()) if PATH.exists() else dict(started=START,definitions_frozen="2026-12-11",entries={})
    rows,calendar,names,asof,counts,quality=load_recent(weeks=130)   # 130: the hw_cross_bo rule needs a 120-week average
    for x in rows:
        for k in ("open","high","low","close","turnover"):x[k]=float(x[k])
    membership=json.loads(Path("research/status/industry_mapping.json").read_text())["membership"]
    now=datetime.now(timezone.utc).isoformat();added=0
    from . import dart_multi
    from .exploratory_earnings import earnings_lookup
    records=dart_multi.build(dart_multi.load())[0]
    look=earnings_lookup(records)
    from .exploratory_profit_gap import ttm_lookup
    for e in new_signals(rows,calendar,names,membership,look=look,profit=ttm_lookup(records))+owner_pick_signals(names)+owner_reject_signals(names)+theme_list_signals(names):
        k=key(e)
        if k not in log["entries"]:
            e.update(logged_at_utc=now,data_through=str(asof),status="pending");log["entries"][k]=e;added+=1
    # Extra attribute recorded before any entry (rule definitions unchanged): the owner's weekly picture
    # at the last completed week before a breakout, so the frozen breakout+picture+attention combination can be tracked.
    from .exploratory_breakout import shape_at,bottom_shape_at
    wb=weekly(rows,calendar,last_completed(asof))
    for e in log["entries"].values():
        if e["rule"]=="breakout_conf" and "weekly_shape" not in e and e.get("status")=="pending":
            d=date.fromisoformat(e["signal_date"])
            e["weekly_shape"]=shape_at(wb.get(e["code"],[]),week_end(d)-timedelta(days=7))
    for e in log["entries"].values():
        # owner's bottom correction (2026-12-12): recorded as an extra attribute; stack entries use their own signal week
        if e["rule"] in ("breakout_conf","stack_x10_shape") and "bottom_shape" not in e and e.get("status")=="pending":
            d=date.fromisoformat(e["signal_date"])
            w=week_end(d)-timedelta(days=7) if e["rule"]=="breakout_conf" else week_end(d)
            e["bottom_shape"]=bottom_shape_at(wb.get(e["code"],[]),w)
    pos={d:i for i,d in enumerate(calendar)}
    by=defaultdict(list)
    for x in rows:by[x["code"]].append(x)
    # Market caution (owner, 2026-12-14): index state recorded as an attribute only; no rule uses it.
    for v in by.values():v.sort(key=lambda x:x["date"])
    market_now=market_caution(by,calendar)
    for e in log["entries"].values():
        if e.get("status")=="pending" and "market_m3" not in e:
            st=market_now["_series"].get(e["code"].split(":")[0])
            if st:
                x=state_on(st,date.fromisoformat(e["signal_date"]))
                if x:e["market_m3"],e["market_m5"]=x["M3"],x["M5"]
    log["market_now"]={m:v for m,v in market_now.items() if m!="_series"}
    add_signal_fields(log,by,calendar,wb,records)
    # Owner price rule (2026-12-21, OWNER_HYPOTHESIS 6-라): market cap at the signal day, an attribute only.
    for e in log["entries"].values():
        if e.get("status")=="pending" and "market_cap_eok" not in e:
            xs=[x for x in by.get(e["code"],[]) if str(x["date"])<=e["signal_date"] and x.get("listed_shares")]
            if xs:e["market_cap_eok"]=round(float(xs[-1]["close"])*float(xs[-1]["listed_shares"])/1e8)
    for e in log["entries"].values():
        if e.get("status")=="pending" and "named_theme" not in e:e["named_theme"]=named_theme(e.get("name"),e["signal_date"])
    for e in log["entries"].values():
        if e.get("status") in ("closed","not_filled"):continue
        s=sorted(by.get(e["code"],[]),key=lambda x:x["date"])
        if s:update_outcome(e,s,calendar,pos)
    log.update(checked_at_utc=now,data_through=str(asof),entry_count=len(log["entries"]),
        warning="Prospective log: entries are recorded before outcomes. Raw prices. Not a recommendation.")
    PATH.write_text(json.dumps(log,ensure_ascii=False,default=str,indent=1)+"\n")
    print("forward log",added,"added",len(log["entries"]),"total")
if __name__=="__main__":main()
