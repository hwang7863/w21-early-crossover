"""Exploratory standalone-quarter records from receipt-specific XBRL facts (research/status/xbrl_facts).

Output records match research.fundamentals.features(require_verified=False):
  code, scope, year, quarter, revenue, operating_profit, receipt, available_on, currency,
  period_basis="standalone_quarter", verified=False, derivation.
available_on is the first weekday strictly after the receipt date (filings often land after the close).
Standalone quarters come from 3-month contexts in the same receipt, else from cumulative contexts
(same receipt first, then the latest earlier receipt of the same company), e.g. Q4 = annual - nine months.
Nothing here is verified; restatements are kept as later versions and never backdated.
"""
import json,sys
from calendar import monthrange
from collections import Counter,defaultdict
from datetime import date,timedelta
from pathlib import Path

FOLDER=Path("research/status/xbrl_facts")
ITEMS=("revenue","operating_profit")

def next_weekday(yyyymmdd):
    d=date(int(yyyymmdd[:4]),int(yyyymmdd[4:6]),int(yyyymmdd[6:]))+timedelta(days=1)
    while d.weekday()>=5:d+=timedelta(days=1)
    return d.strftime("%Y%m%d")

def months(start,end):
    """Whole-month length of a period starting on day 1 and ending on a month end, else None."""
    s=date.fromisoformat(start);e=date.fromisoformat(end)
    if s.day!=1 or e.day!=monthrange(e.year,e.month)[1]:return None
    n=(e.year-s.year)*12+e.month-s.month+1
    return n if 1<=n<=12 else None

def quarter_key(end):
    e=date.fromisoformat(end)
    return (e.year,(e.month-1)//3+1) if e.month%3==0 else None

def shift_end(end,back):
    e=date.fromisoformat(end);m=e.year*12+e.month-1-back;y,mm=divmod(m,12)
    return date(y,mm+1,monthrange(y,mm+1)[1]).isoformat()

def receipt_periods(item):
    """{scope: {(start,end): {item: value}}} with conflicting duplicates dropped."""
    out=defaultdict(lambda:defaultdict(dict));bad=set()
    for name,start,end,scope,value in item.get("facts",[]):
        if scope not in ("CFS","OFS") or name not in ITEMS:continue
        cell=out[scope][(start,end)]
        if name in cell and cell[name]!=value:bad.add((scope,start,end,name))
        cell[name]=value
    for scope,start,end,name in bad:out[scope][(start,end)].pop(name,None)
    return out

def build(receipts):
    """receipts: {rcept_no: shard item}. Returns standalone-quarter records sorted by (code, available_on)."""
    by_corp=defaultdict(list)
    for no,item in receipts.items():
        if item.get("status")=="facts_extracted" and item.get("stock_code"):by_corp[item["corp_code"]].append((item["received"],no,item))
    records=[]
    for corp,rows in by_corp.items():
        rows.sort()
        known=defaultdict(dict)  # scope -> {(start,end): {item: value}} latest known cumulative/quarter values
        for received,no,item in rows:
            avail=next_weekday(received)
            periods=receipt_periods(item)
            for scope,cells in periods.items():
                local=dict(known[scope]);local.update(cells)
                done={}
                for (start,end),vals in cells.items():
                    n=months(start,end);key=quarter_key(end)
                    if n is None or key is None or n%3:continue
                    if n==3:quarter={k:vals.get(k) for k in ITEMS};how="three_month_context"
                    else:
                        prior=(start,shift_end(end,3));base=local.get(prior)
                        if base is None:continue
                        quarter={k:(vals[k]-base[k]) if vals.get(k) is not None and base.get(k) is not None else None for k in ITEMS}
                        how="cumulative_same_receipt" if prior in cells else "cumulative_earlier_receipt"
                    old=done.get(key)
                    if old and old[1]=="three_month_context":continue
                    done[key]=(quarter,how)
                for (y,q),(vals,how) in done.items():
                    if all(vals[k] is None for k in ITEMS):continue
                    records.append(dict(code=item["stock_code"],corp_code=corp,scope=scope,year=y,quarter=q,receipt=no,available_on=avail,
                        currency="KRW",period_basis="standalone_quarter",verified=False,derivation=how,**vals))
                known[scope].update(cells)
    records.sort(key=lambda x:(x["code"],x["available_on"],x["receipt"],x["scope"],x["year"],x["quarter"]))
    return records

def load(folder=FOLDER):
    receipts={}
    for p in sorted(folder.glob("[0-9][0-9][0-9][0-9].json")):receipts.update(json.loads(p.read_text()))
    return receipts

def main():
    receipts=load();records=build(receipts)
    years=Counter(f'{x["year"]}Q{x["quarter"]}' for x in records if x["scope"]=="CFS")
    out=dict(receipts=len(receipts),records=len(records),companies=len({x["code"] for x in records}),
        by_derivation=dict(Counter(x["derivation"] for x in records)),cfs_records_by_quarter=dict(sorted(years.items())),
        verified=False,warning="Exploratory XBRL quarters; not verified. Use fundamentals.features(require_verified=False) only for labelled exploratory studies.")
    Path("research/status/xbrl_quarters_summary.json").write_text(json.dumps(out,ensure_ascii=False,indent=1)+"\n")
    print(json.dumps(out,ensure_ascii=False)[:1500])
if __name__=="__main__":main()
