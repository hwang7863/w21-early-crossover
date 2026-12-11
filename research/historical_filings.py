"""Historical periodic filing inventory by market class, not today's stock membership.
No current financial values are treated as historical. Bounded resumable pages.
"""
import os,json,urllib.request,urllib.parse
from pathlib import Path
from datetime import date,datetime,timezone,timedelta

RECENT_PILOT=os.environ.get("W21_RECENT_PILOT")=="1"
START=date(2025,1,1) if RECENT_PILOT else date(2021,1,1)
END=date(2026,11,30)
EARLY_START=date(2018,3,1);EARLY_END=START-timedelta(days=1)
CLASSES=("Y","K")

def fetch_page(params):
    try:
        with urllib.request.urlopen("https://opendart.fss.or.kr/api/list.json?"+urllib.parse.urlencode(params),timeout=20) as res:return json.load(res)
    except Exception:raise RuntimeError("DART request failed") from None

def advance(state,key,last,pages,fetch=fetch_page):
    """Walk one inventory segment forward from its cursor; returns pages used. Mutates state."""
    cur=state["cursor"]
    used=0
    while used<pages:
        day=date.fromisoformat(cur["day"])
        if day>last:state["complete"]=True;break
        end=min(day+timedelta(days=27),last)
        market=CLASSES[cur["market"]]
        params=dict(crtfc_key=key,bgn_de=day.strftime("%Y%m%d"),end_de=end.strftime("%Y%m%d"),corp_cls=market,pblntf_ty="A",last_reprt_at="N",page_no=cur["page"],page_count=100)
        data=fetch(params);used+=1
        status=data.get("status")
        if status not in ("000","013"):raise RuntimeError("DART inventory status "+str(status))
        items=data.get("list",[])
        if status=="000" and (not isinstance(items,list) or not items or int(data["page_no"])!=cur["page"]):raise ValueError("unexpected page")
        for x in items:
            receipt=x["rcept_no"]
            if not receipt.isdigit() or len(receipt)!=14 or not params["bgn_de"]<=x["rcept_dt"]<=params["end_de"]:raise ValueError("invalid receipt")
            item={k:x.get(k) for k in ("corp_code","corp_name","stock_code","corp_cls","rcept_no","rcept_dt","report_nm","rm")}
            old=state["receipts"].get(receipt)
            if old and old!=item:raise ValueError("conflicting receipt")
            state["receipts"][receipt]=item
        if status=="000" and cur["page"]<int(data["total_page"]):cur["page"]+=1
        else:
            cur["page"]=1
            cur["market"]+=1
            if cur["market"]==len(CLASSES):
                cur["market"]=0
                cur["day"]=str(end+timedelta(days=1))
    if date.fromisoformat(cur["day"])>last:state["complete"]=True
    return used

def main(fetch=fetch_page):
    key=os.environ["DART_API_KEY"]
    pages=int(os.environ.get("W21_FILINGS_PAGES",150))
    folder=Path("research/status/recent_pilot" if RECENT_PILOT else "research/status")
    folder.mkdir(parents=True,exist_ok=True)
    p=folder/"historical_filings.json"
    state=json.loads(p.read_text()) if p.exists() else dict(cursor=dict(day=str(START),market=0,page=1),receipts={},complete=False)
    # The early segment (warm-up for the 2019 price backfill) shares the receipt map but has its own cursor.
    early=state.get("early") or dict(cursor=dict(day=str(EARLY_START),market=0,page=1),complete=RECENT_PILOT)
    if state["complete"] and early["complete"]:return
    used=0
    if not state["complete"]:used=advance(state,key,END,pages,fetch)
    if not early["complete"] and used<pages:
        part=dict(cursor=early["cursor"],receipts=state["receipts"],complete=False)
        advance(part,key,EARLY_END,pages-used,fetch)
        early=dict(cursor=part["cursor"],complete=part["complete"],start=str(EARLY_START),end=str(EARLY_END))
    state["early"]=early
    state.update(inventory_complete=state["complete"] and early["complete"],checked_at_utc=datetime.now(timezone.utc).isoformat(),receipt_count=len(state["receipts"]),historical_eligible=False,warning="Discovery only: market-class response may reflect current classifications; delisted entities and historical membership must be reconciled. Receipt-specific amounts and first usable session not verified.")
    p.write_text(json.dumps(state,ensure_ascii=False,separators=(",",":"))+"\n")
if __name__=="__main__":main()
