"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-21): owner "그렇게 되면 기준이 달라지니 다시 내 가설을 계산해 볼래? 여태 내가
너에게 준 시험들". Re-runs each owner test unchanged, except that the sample keeps only stock-weeks whose signal day (the
session before entry) had a RAW close >= 3,000 won and a market cap (raw close x KRX listed shares) >= 100bn won
(OWNER_HYPOTHESIS 6-라). Rows with no listed-shares figure that day are left out. The raw values are captured before price
adjustment, so the filter uses what was visible on that day. Each test keeps its own pass rule and judged cohort; results
are written next to the originals as *_filtered.json and the originals are restored untouched.
Usage: python -m research.exploratory_filtered <module>   (module in TESTS)"""
import sys,json,importlib
from bisect import bisect_left
from pathlib import Path
from . import exploratory_discovery as dsc
from . import exploratory_events as ev
from . import price_adjustment as pa

MIN_PRICE=3000;MIN_CAP=1e11
TESTS={"exploratory_owner_v3":"research/status/exploratory_owner_v3_adjusted.json",
       "exploratory_owner_large":"research/status/exploratory_owner_large_adjusted.json",
       "exploratory_owner_earn":"research/status/exploratory_owner_earn_adjusted.json",
       "exploratory_owner_gc":"research/status/exploratory_owner_gc_adjusted.json",
       "exploratory_gc_combo":"research/status/exploratory_gc_combo_adjusted.json",
       "exploratory_theme_wave2":"research/status/exploratory_theme_wave2_adjusted.json",
       "exploratory_lookalike":"research/status/exploratory_lookalike_adjusted.json",
       "exploratory_reasons":"research/status/exploratory_reasons_adjusted.json"}
GATE=set();SEEN={"rows":0,"kept":0}

def ok(row):
    sh=row.get("listed_shares")
    return row["close"]>=MIN_PRICE and sh is not None and row["close"]*sh>=MIN_CAP

def build_gate(rows):
    for x in rows:
        if ok(x):GATE.add((x["code"],str(x["date"])))

_apply=pa.apply_factors
def apply_factors(rows,factors):
    build_gate(rows);return _apply(rows,factors)

_load=ev.load
def load(keep=(),adjusted=None):
    keep=tuple(keep)+(() if "listed_shares" in keep else ("listed_shares",))
    n=len(GATE);out=_load(keep=keep,adjusted=adjusted)
    if len(GATE)==n:build_gate(out[0])
    return out

_sample=dsc.sample
def sample(rows,calendar,names,first,last):
    out=[]
    for r in _sample(rows,calendar,names,first,last):
        i=bisect_left(calendar,__import__("datetime").date.fromisoformat(r["entry"]))-1
        SEEN["rows"]+=1
        if i>=0 and (r["code"],str(calendar[i])) in GATE:out.append(r);SEEN["kept"]+=1
    return out

def main(name):
    path=Path(TESTS[name]);orig=path.read_text() if path.exists() else None
    pa.apply_factors=apply_factors;ev.load=load;dsc.sample=sample
    try:
        m=importlib.import_module("research."+name)
        (getattr(m,"main",None) or importlib.import_module("research.exploratory_owner_earn").main)()
    finally:
        new=path.read_text() if path.exists() else "{}"
        if orig is not None:path.write_text(orig)
    d=json.loads(new);d.update(filter=dict(min_price=MIN_PRICE,min_cap_won=MIN_CAP,sample_rows=SEEN["rows"],kept=SEEN["kept"],
        note="owner price rule applied to the sample; everything else as the original test"))
    Path(str(path).replace("_adjusted.json","_filtered.json")).write_text(json.dumps(d,ensure_ascii=False,default=str,indent=1)+"\n")
    print(name,"kept",SEEN)
if __name__=="__main__":main(sys.argv[1])
