"""Fast exploratory quarterly revenue / operating profit from OpenDART fnlttMultiAcnt (major accounts,
up to 100 companies per request). Added 2026-12-12 because receipt-level XBRL downloads (xbrl_collect)
run at ~200 receipts per 10 minutes and GitHub schedules fire irregularly: 47k receipts would take months.

Point in time: every value carries the rcept_no it came from, and is usable only from the weekday after
that receipt's date (first 8 digits of rcept_no). If the API returns a corrected filing, the correction's
later date is used, so values never reach back before they existed (conservative; the original version is
simply missing). Not verified: account names are DART's standard major accounts; companies are those
currently mapped (delisted companies are missing, a survivorship gap). Exploratory only.

Quarters: Q1 = Q1 report three-month amount; Q2/Q3 = three-month amount (thstrm_amount) of the half/Q3 report,
cross-checked against cumulative differences; Q4 = annual minus Q3 cumulative, available from the later receipt.
"""
import json,os,time,urllib.request,urllib.parse
from collections import defaultdict,Counter
from datetime import datetime,timezone,date,timedelta
from pathlib import Path

FOLDER=Path("research/status/dart_multi")
REPORTS=(("11013",1),("11012",2),("11014",3),("11011",4))
ACCOUNTS={"매출액":"revenue","영업이익":"operating_profit"}
FIRST_YEAR=2018

def amount(v):
    if v in (None,"","-"):return None
    try:return float(str(v).replace(",",""))
    except ValueError:return None

def fetch(corps,year,reprt,key,timeout=30):
    params=urllib.parse.urlencode(dict(crtfc_key=key,corp_code=",".join(corps),bsns_year=year,reprt_code=reprt))
    try:
        with urllib.request.urlopen("https://opendart.fss.or.kr/api/fnlttMultiAcnt.json?"+params,timeout=timeout) as r:data=json.load(r)
    except Exception:
        raise RuntimeError("DART request failed; credentials omitted") from None
    if data.get("status")=="013":return []
    if data.get("status")!="000":raise RuntimeError("DART status "+str(data.get("status")))
    return data.get("list",[])

def compact(rows):
    """API rows -> {corp_code: {rcept_no, stock_code, CFS/OFS: {revenue:(3m, cumulative), ...}}}"""
    out={}
    for x in rows:
        item=ACCOUNTS.get((x.get("account_nm") or "").strip())
        scope=x.get("fs_div")
        if not item or scope not in ("CFS","OFS") or not x.get("corp_code"):continue
        c=out.setdefault(x["corp_code"],dict(rcept_no=x.get("rcept_no"),stock_code=(x.get("stock_code") or "").strip()))
        c.setdefault(scope,{})[item]=[amount(x.get("thstrm_amount")),amount(x.get("thstrm_add_amount"))]
        c.setdefault("currency",x.get("currency") or "KRW")
    return out

def next_weekday(d):
    d=datetime.strptime(d,"%Y%m%d").date()+timedelta(days=1)
    while d.weekday()>=5:d+=timedelta(days=1)
    return d.strftime("%Y%m%d")  # same string form as xbrl_quarters, compared with YYYYMMDD as-of dates

def build(shards):
    """shards: {(year, quarter): {corp: compact}} -> standalone-quarter records (fundamentals.features format)."""
    records=[];checks=Counter()
    corps={c for s in shards.values() for c in s}
    for corp in corps:
        for year in sorted({y for y,_ in shards}):
            got={q:shards.get((year,q),{}).get(corp) for q in (1,2,3,4)}
            for scope in ("CFS","OFS"):
                cum={}
                for q in (1,2,3,4):
                    g=got[q]
                    if not g or scope not in g or not g.get("rcept_no") or not g.get("stock_code"):continue
                    vals={};receipt=g["rcept_no"];avail=next_weekday(receipt[:8]);how="three_month"
                    for item in ACCOUNTS.values():
                        three,total=(g[scope].get(item) or [None,None])
                        if q==1:v=three;cum[(item,1)]=three
                        elif q in (2,3):
                            v=three;cum[(item,q)]=total
                            prev=cum.get((item,q-1))
                            if three is not None and total is not None and prev is not None:
                                checks["agree" if abs(prev+three-total)<=max(1.0,abs(total)*.001) else "disagree"]+=1
                        else:
                            prev=cum.get((item,3));v=None if three is None or prev is None else three-prev;how="annual_minus_q3"
                        vals[item]=v
                    if q==4:
                        g3=got[3]
                        if not g3:continue
                        receipt=max(receipt,g3["rcept_no"]);avail=next_weekday(receipt[:8])
                    if all(v is None for v in vals.values()):continue
                    records.append(dict(code=g["stock_code"],corp_code=corp,scope=scope,year=year,quarter=q,receipt=receipt,available_on=avail,
                        currency=g.get("currency","KRW"),period_basis="standalone_quarter",verified=False,derivation=how,source="fnlttMultiAcnt",**vals))
    records.sort(key=lambda x:(x["code"],x["available_on"],x["receipt"],x["scope"],x["year"],x["quarter"]))
    return records,checks

def load(folder=FOLDER):
    shards={}
    for p in folder.glob("[0-9]*_[0-9].json"):
        y,q=p.stem.split("_");shards[(int(y),int(q))]=json.loads(p.read_text())["companies"]
    return shards

def main():
    key=os.environ.get("DART_API_KEY")
    if not key:raise SystemExit("DART_API_KEY missing")
    budget=float(os.environ.get("W21_MULTI_SECONDS",1500));start=time.monotonic()
    corps=sorted(json.loads(Path("research/status/industry_mapping.json").read_text())["companies"])
    batches=[corps[i:i+100] for i in range(0,len(corps),100)]
    FOLDER.mkdir(parents=True,exist_ok=True)
    today=date.today();calls=errors=0;workers=int(os.environ.get("W21_MULTI_WORKERS",4))
    from concurrent.futures import ThreadPoolExecutor
    # Study window first (2021 onward), then the earlier years for the unseen 2019-2020 test.
    years=list(range(2021,today.year+1))+list(range(FIRST_YEAR,2021))
    stop=False;remaining=0
    for year in years:
        for reprt,q in REPORTS:
            path=FOLDER/f"{year}_{q}.json"
            shard=json.loads(path.read_text()) if path.exists() else dict(year=year,quarter=q,reprt_code=reprt,done_batches=[],companies={})
            todo=[i for i in range(len(batches)) if i not in shard["done_batches"]]
            # recent periods are re-asked about once a day after completion, so late filings arrive
            if not todo and year>=today.year-1:
                last=shard.get("refreshed_at_utc")
                if not last or datetime.now(timezone.utc)-datetime.fromisoformat(last)>timedelta(hours=20):
                    todo=list(range(len(batches)));shard["refreshed_at_utc"]=datetime.now(timezone.utc).isoformat()
            if stop or time.monotonic()-start>budget:
                remaining+=len(todo);continue
            def one(i):
                try:return i,fetch(batches[i],year,reprt,key),None
                except RuntimeError as e:return i,None,str(e)
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futures=[];
                for i in todo:futures.append(pool.submit(one,i))
                for f in futures:
                    i,rows,err=f.result()
                    if err:
                        errors+=1;print("batch",year,q,i,err,flush=True)
                        if "020" in err:stop=True
                        continue
                    calls+=1;shard["companies"].update(compact(rows))
                    if i not in shard["done_batches"]:shard["done_batches"].append(i)
            remaining+=len(batches)-len(shard["done_batches"])
            shard["checked_at_utc"]=datetime.now(timezone.utc).isoformat();shard["batches_total"]=len(batches)
            path.write_text(json.dumps(shard,ensure_ascii=False,separators=(",",":"))+"\n")
            print(year,q,len(shard["done_batches"]),"/",len(batches),"companies",len(shard["companies"]),f"elapsed {time.monotonic()-start:.0f}s",flush=True)
    records,checks=build(load())
    by=Counter(f'{x["year"]}Q{x["quarter"]}' for x in records if x["scope"]=="CFS")
    summary=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),calls=calls,errors=errors,batches_remaining=remaining,
        daily_limit_hit=stop,records=len(records),
        companies=len({x["code"] for x in records}),cfs_records_by_quarter=dict(sorted(by.items())),
        three_month_vs_cumulative=dict(checks),verified=False,
        warning="Exploratory; availability from each value's own receipt date; current companies only (survivorship gap).")
    (FOLDER/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=1)+"\n")
    print(json.dumps(summary,ensure_ascii=False)[:1500])
if __name__=="__main__":main()
