"""Read-only OpenDART discovery client. No automatic persistence or live scheduling.
Latest financial statement API responses are NOT point-in-time historical evidence.
Historical use requires receipt-specific XBRL, verified quarter and availability date.
"""
import os,json,urllib.request,urllib.parse
from datetime import date

BASE="https://opendart.fss.or.kr/api/"

class Budget:
    """Wall-clock budget for a batch of DART requests so a slow API cannot cancel the whole job.
    Companies not reached are reported as not queried instead of silently missing."""
    def __init__(self,env_name,default_seconds):
        import time
        self._time=time.monotonic
        self.start=self._time()
        self.seconds=float(os.environ.get(env_name,default_seconds))
    def elapsed(self):return self._time()-self.start
    def exhausted(self):return self.elapsed()>=self.seconds
    def progress(self,label,done,total):
        if done%10==0 or done==total:print(f"{label} {done}/{total} elapsed {self.elapsed():.0f}s",flush=True)
def request_json(endpoint,params,key=None):
    if endpoint not in ("list.json","fnlttSinglAcntAll.json"): raise ValueError("unsupported endpoint")
    key=key or os.environ["DART_API_KEY"]
    url=BASE+endpoint+"?"+urllib.parse.urlencode(dict(params,crtfc_key=key))
    try:
        with urllib.request.urlopen(url,timeout=20) as response:
            data=json.load(response)
    except Exception:
        raise RuntimeError("DART request failed; credentials omitted") from None
    if data.get("status")=="013": return []
    if data.get("status")!="000": raise RuntimeError("DART status "+str(data.get("status")))
    return data.get("list",[])

def filings(corp_code,begin,end,page=1,key=None):
    if len(corp_code)!=8 or not corp_code.isdigit(): raise ValueError("corp_code")
    if not isinstance(begin,date) or not isinstance(end,date) or begin>end: raise ValueError("date range")
    return request_json("list.json",dict(corp_code=corp_code,bgn_de=begin.strftime("%Y%m%d"),end_de=end.strftime("%Y%m%d"),last_reprt_at="N",pblntf_ty="A",page_no=page,page_count=100),key)

def current_statement(corp_code,year,report_code,scope="CFS",key=None):
    if report_code not in ("11013","11012","11014","11011") or scope not in ("CFS","OFS"): raise ValueError("invalid report")
    rows=request_json("fnlttSinglAcntAll.json",dict(corp_code=corp_code,bsns_year=year,reprt_code=report_code,fs_div=scope),key)
    return {"rows":rows,"verified":False,"historical_eligible":False,"reason":"receipt-specific version and publication timing not yet verified"}
