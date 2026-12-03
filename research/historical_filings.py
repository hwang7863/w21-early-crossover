"""Historical periodic filing inventory by market class, not today's stock membership.
No current financial values are treated as historical. Bounded resumable pages.
"""
import os,json,urllib.request,urllib.parse
from pathlib import Path
from datetime import date,datetime,timezone,timedelta

RECENT_PILOT=os.environ.get("W21_RECENT_PILOT")=="1"
START=date(2025,1,1) if RECENT_PILOT else date(2021,1,1)
END=date(2026,11,30)
def main():
    key=os.environ["DART_API_KEY"]
    folder=Path("research/status/recent_pilot" if RECENT_PILOT else "research/status")
    folder.mkdir(parents=True,exist_ok=True)
    p=folder/"historical_filings.json"
    state=json.loads(p.read_text()) if p.exists() else dict(cursor=dict(day=str(START),market=0,page=1),receipts={},complete=False)
    if state["complete"]:return
    classes=("Y","K")
    cur=state["cursor"]
    for _ in range(20):
        day=date.fromisoformat(cur["day"])
        if day>END:state["complete"]=True;break
        end=min(day+timedelta(days=27),END)
        market=classes[cur["market"]]
        params=dict(crtfc_key=key,bgn_de=day.strftime("%Y%m%d"),end_de=end.strftime("%Y%m%d"),corp_cls=market,pblntf_ty="A",last_reprt_at="N",page_no=cur["page"],page_count=100)
        try:
            with urllib.request.urlopen("https://opendart.fss.or.kr/api/list.json?"+urllib.parse.urlencode(params),timeout=20) as res:data=json.load(res)
        except Exception:raise RuntimeError("DART request failed") from None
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
            if cur["market"]==len(classes):
                cur["market"]=0
                cur["day"]=str(end+timedelta(days=1))
    if date.fromisoformat(cur["day"])>END:state["complete"]=True
    state.update(checked_at_utc=datetime.now(timezone.utc).isoformat(),receipt_count=len(state["receipts"]),historical_eligible=False,warning="Discovery only: market-class response may reflect current classifications; delisted entities and historical membership must be reconciled. Receipt-specific amounts and first usable session not verified.")
    p.write_text(json.dumps(state,ensure_ascii=False,separators=(",",":"))+"\n")
if __name__=="__main__":main()
