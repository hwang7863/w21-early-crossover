import os, json, urllib.request, argparse
p=argparse.ArgumentParser()
p.add_argument("date", help="YYYYMMDD")
a=p.parse_args()
if len(a.date)!=8 or not a.date.isdigit(): raise SystemExit("Invalid date")
key=os.environ["KRX_API_KEY"]
for market, endpoint in [("KOSPI","stk_bydd_trd"),("KOSDAQ","ksq_bydd_trd")]:
    url="https://data-dbg.krx.co.kr/svc/apis/sto/"+endpoint+"?basDd="+a.date
    req=urllib.request.Request(url, headers={"AUTH_KEY":key,"Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        rows=json.load(r).get("OutBlock_1")
    if not isinstance(rows,list): raise SystemExit("Unexpected response")
    print(market, len(rows), "rows")
