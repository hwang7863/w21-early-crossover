import json,os,sys,tempfile,threading,unittest,importlib.util
from datetime import datetime,timedelta
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
SP=importlib.util.spec_from_file_location("w21_alert",Path(__file__).parents[1]/"live"/"w21_alert.py");m=importlib.util.module_from_spec(SP);SP.loader.exec_module(m)
def run(rank_at,burst_at,until=(15,32)):
    e=m.Engine({"111111":("가","HW520")});t=datetime(2026,12,29,9,0,tzinfo=m.KST);v=0;alerts=[]
    while (t.hour,t.minute)<until:
        v+=10 if not(burst_at and burst_at<=t<burst_at+timedelta(minutes=5)) else 100
        r={"999999":(1,"늘")}
        if rank_at and t>=rank_at:r["111111"]=(7,"가")
        if t.hour>=11:r["222222"]=(9,"나")
        mins=(t.hour-9)*60+t.minute;q={"111111":(1000+mins,v,"+1.0"),"222222":(500,1,"0")}
        alerts+=e.step(t,r,{c:q[c] for c in e.watch() if c in q});t+=timedelta(seconds=30)
    return e,alerts
T=datetime(2026,12,29,10,0,tzinfo=m.KST)
class Api(BaseHTTPRequestHandler):
    log=[];expired=True
    def do_POST(self):
        b=json.loads(self.rfile.read(int(self.headers["Content-Length"])));a=self.headers.get("api-id");Api.log.append((self.path,a,b));code=200
        if self.path=="/oauth2/token":d=dict(token="T",return_code=0)
        elif a=="ka00198" and Api.expired:Api.expired=False;code=401;d={}
        elif a=="ka00198":d=dict(return_code=0,item_inq_rank=[dict(stk_cd="A005930",stk_nm="삼성전자",bigd_rank="1"),dict(stk_cd="000660_AL",stk_nm="하이닉스",bigd_rank="0")])
        elif a=="ka10095":d=dict(return_code=0,atn_stk_infr=[dict(stk_cd=c,cur_prc="-71,000",trde_qty="123",flu_rt="-1.2") for c in b["stk_cd"].split("|")])
        else:d={}
        s=json.dumps(d).encode();self.send_response(code);self.send_header("Content-Length",str(len(s)));self.end_headers();self.wfile.write(s)
    def log_message(self,*a):pass
class E(unittest.TestCase):
    def test_alert_needs_rank_and_burst(self):
        e,a=run(T,T+timedelta(minutes=20));self.assertEqual(len(a),1);x=a[0];self.assertGreaterEqual(x["at"],T+timedelta(minutes=20));self.assertGreaterEqual(x["burst"],3)
        i=(x["at"]-T.replace(hour=9)).total_seconds()/60
        self.assertEqual(x["entry"],1000+int(i+.5));self.assertEqual(x["p10"],1000+int(i+10));self.assertEqual(x["p30"],1000+int(i+30));self.assertEqual(x["close"],1391)
        self.assertEqual({y["kind"] for y in e.events},{"RANK","ALERT","CONTROL"});self.assertIn("7위",m.text(x))
        self.assertNotIn("999999",{y["code"] for y in e.events})
    def test_one_condition_only_is_silent(self):
        e,a=run(T,None);self.assertEqual((a,sorted(y["kind"] for y in e.events)),([],["CONTROL","RANK"]))
        e,a=run(None,T);self.assertEqual((a,sorted(y["kind"] for y in e.events)),([],["BURST","CONTROL"]))
    def test_closed_market_records_nothing(self):
        e=m.Engine({"111111":("가","HW520")});t=T
        for i in range(40):e.step(t+timedelta(seconds=30*i),{"222222":(1,"나")} if i>5 else {"999999":(1,"늘")},{"111111":(1000,500,"0")})
        self.assertEqual(e.events,[])
    def test_client_and_no_orders(self):
        s=HTTPServer(("127.0.0.1",0),Api);threading.Thread(target=s.serve_forever,daemon=True).start();m.BASE=f"http://127.0.0.1:{s.server_port}"
        try:
            k=m.Kiwoom("a","b");self.assertEqual(k.ranking(),{"005930":(1,"삼성전자"),"000660":(2,"하이닉스")});self.assertEqual(sum(p=="/oauth2/token" for p,_,_ in Api.log),2)
            self.assertEqual(len(k.quotes([f"{i:06d}" for i in range(90)])),90);self.assertEqual(k.quotes(["005930"])["005930"],(71000.0,123.0,"-1.2"));n=len(Api.log)
            with self.assertRaises(PermissionError):k.call("kt10000",{})   # buy order
            self.assertEqual(len(Api.log),n)
        finally:s.shutdown();s.server_close()
    def test_save_and_summary(self):
        with tempfile.TemporaryDirectory() as d:
            m.HOME=Path(d);e,_=run(T,T+timedelta(minutes=20));m.save(e.events,"2026-12-29");m.save(e.events,"2026-12-29")
            o=m.summary();self.assertEqual(o["ALERT"]["close"][0],1);self.assertEqual(o["CONTROL"]["p10"][0],1)
if __name__=="__main__":unittest.main()
