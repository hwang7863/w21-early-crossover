"""W21 장중 알림 (조회 전용). Owner 2026-12-28: alert when one of OUR candidates shows up in Kiwoom's real-time inquiry ranking with a
volume burst. Runs on the owner's own computer (Kiwoom accepts only registered IP addresses). Python standard library only.
It can NOT trade: only the calls in ALLOWED are possible. Keys stay in a local file outside this folder and are never printed.

Definitions, frozen 2026-12-28 before any record exists:
  ranking   ka00198 with qry_tp 5 (30-second basis), polled every 30 seconds, regular session 09:00-15:30 KST
  burst     volume of the last 5 minutes >= 3x today's average 5-minute volume before it; only after 09:15
  ALERT     our candidate, in the ranking now, burst            -> phone message
  RANK      our candidate newly in the ranking, no burst        -> record only
  BURST     our candidate, burst, not in the ranking            -> record only
  CONTROL   any other stock newly in the ranking                -> record only (comparison)
Each kind at most once per stock and day; stocks already in the first ranking of the run are not "new". Entry price = the NEXT poll, about
30 seconds later (nobody can buy at the price that triggered). Followed at +10 min, +30 min and the close. COST 0.5% per round trip."""
import csv,getpass,json,os,re,secrets,sys,time,urllib.error,urllib.request
from collections import defaultdict,deque
from datetime import datetime,timedelta,timezone
from pathlib import Path

for _s in (sys.stdout,sys.stderr):                       # Windows consoles may default to a code page without Korean
    if hasattr(_s,"reconfigure"):_s.reconfigure(encoding="utf-8",errors="replace")
KST=timezone(timedelta(hours=9));BASE=os.environ.get("W21_BASE","https://api.kiwoom.com");NTFY=os.environ.get("W21_NTFY","https://ntfy.sh")
LIST_URL=os.environ.get("W21_LIST","https://raw.githubusercontent.com/hwang7863/w21-early-crossover/main/research/status/hw520_preview.json")
ALLOWED={"au10001":"/oauth2/token","ka00198":"/api/dostk/stkinfo","ka10095":"/api/dostk/stkinfo"}
HOME=Path(os.environ.get("W21_HOME",Path.home()/"W21알림"));HERE=Path(__file__).resolve().parent
POLL=30;BURST=3.0;WINDOW=5;COST=.005;CHUNK=40
LISTS={"calm_cross":"조용한 골든크로스","hw520":"HW520","minervini_only":"미너비니 돌파","waiting_hw520":"HW520 대기"}
FIELDS=["date","kind","code","name","list","time","rank","burst","trigger","entry","p10","p30","close"]

def num(x):
    try:return abs(float(str(x).replace(",","").replace("+","").replace("--","-")))
    except ValueError:return None
def code_of(x):
    x=str(x).strip().split("_")[0].split(":")[-1];return x[1:] if len(x)==7 and x[0]=="A" else x

class Kiwoom:
    def __init__(self,key,secret):self.key,self.secret,self.token=key,secret,None
    def _post(self,api,body,headers):
        if api not in ALLOWED:raise PermissionError("조회 전용 프로그램입니다: "+api)
        q=urllib.request.Request(BASE+ALLOWED[api],json.dumps(body).encode(),{"Content-Type":"application/json;charset=UTF-8",**headers})
        with urllib.request.urlopen(q,timeout=10) as r:return json.loads(r.read().decode("utf-8"))
    def login(self):
        d=self._post("au10001",dict(grant_type="client_credentials",appkey=self.key,secretkey=self.secret),{})
        self.token=d.get("token")
        if not self.token:raise ConnectionError("키움 접속 실패: "+str(d.get("return_msg","이유 없음")))
    def call(self,api,body):
        for again in (False,True):
            if not self.token:self.login()
            try:d=self._post(api,body,{"authorization":"Bearer "+self.token,"api-id":api,"cont-yn":"N","next-key":""})
            except urllib.error.HTTPError as e:
                if e.code!=401 or again:raise
                self.token=None;continue
            if d.get("return_code") in (0,None,"0"):return d
            if d.get("return_code") in (3,"3") and not again:self.token=None;continue
            raise ConnectionError("키움 응답: "+str(d.get("return_msg")))
    def ranking(self):
        out={}
        for i,x in enumerate(self.call("ka00198",dict(qry_tp="5")).get("item_inq_rank") or []):
            c=code_of(x.get("stk_cd",""))
            if c:out.setdefault(c,(int(num(x.get("bigd_rank")) or 0) or i+1,x.get("stk_nm","")))
        return out
    def quotes(self,codes):
        out={};codes=sorted(codes)
        for i in range(0,len(codes),CHUNK):
            if i:time.sleep(.3)
            for x in self.call("ka10095",dict(stk_cd="|".join(codes[i:i+CHUNK]))).get("atn_stk_infr") or []:
                p,v=num(x.get("cur_prc")),num(x.get("trde_qty"))
                if p and v is not None:out[code_of(x.get("stk_cd",""))]=(p,v,x.get("flu_rt",""))
        return out

class Engine:
    """All decisions; no network, so it can be tested with invented data."""
    def __init__(self,candidates):
        self.c=candidates;self.hist=defaultdict(deque);self.known=None;self.done=set();self.events=[];self.live=False
    def watch(self):return set(self.c)|{e["code"] for e in self.events if not e["close"]}
    def burst(self,code,now):
        h=self.hist[code];start=now.replace(hour=9,minute=0,second=0,microsecond=0)
        if now<start+timedelta(minutes=15) or len(h)<2:return None
        old=next((x for x in h if x[0]<=now-timedelta(minutes=WINDOW)),None)
        if not old:return None
        for x in h:
            if x[0]<=now-timedelta(minutes=WINDOW):old=x
        age=(now-old[0]).total_seconds()/60;before=(old[0]-start).total_seconds()/60
        if age>WINDOW+2 or before<=0 or old[1]<=0:return None
        return ((h[-1][1]-old[1])/age)/(old[1]/before)
    def step(self,now,ranking,quotes):
        """Returns the new ALERT events."""
        for e in self.events:                           # first: prices for older events
            q=quotes.get(e["code"])
            if not q:continue
            age=(now-e["at"]).total_seconds()/60
            if not e["entry"]:e["entry"]=q[0]
            closed=now.hour*60+now.minute>=15*60+31
            for f,m in (("p10",10),("p30",30)):
                if not e[f] and age>=m and not closed:e[f]=q[0]
            if closed:e["close"]=q[0]
        for c,q in quotes.items():
            h=self.hist[c];self.live|=bool(h) and q[1]>h[-1][1];h.append((now,q[1]))   # live: some volume moved (not a holiday)
            while h and h[0][0]<now-timedelta(minutes=WINDOW+3):h.popleft()
        if now.hour*60+now.minute>=15*60+20 or (self.c and not self.live):return []   # closing auction, or market closed
        new=set() if self.known is None else set(ranking)-self.known
        self.known=set(ranking)|(self.known or set());out=[]
        for c in set(self.c)|new:
            r=ranking.get(c);b=self.burst(c,now) if c in self.c else None;hot=b is not None and b>=BURST
            kind=("ALERT" if r and hot else "RANK" if c in new else "BURST" if hot and not r else None) if c in self.c else "CONTROL"
            if not kind or (kind,c) in self.done:continue
            self.done.add((kind,c));name,lst=self.c.get(c,(r[1] if r else "",""));q=quotes.get(c)
            e=dict(date=str(now.date()),kind=kind,code=c,name=name,list=lst,time=now.strftime("%H:%M:%S"),rank=r[0] if r else "",burst=round(b,1) if b else "",
                trigger=q[0] if q else "",entry="",p10="",p30="",close="",at=now,change=q[2] if q else "")
            self.events.append(e)
            if kind=="ALERT":out.append(e)
        return out

def text(e):return f"{e['name']} ({e['list']})\n조회순위 {e['rank']}위, 거래량 평소의 {e['burst']}배\n{e['trigger']:,.0f}원 ({e['change']}%)\n미검증 알림입니다. 사라는 뜻이 아닙니다."

def push(topic,body,title="W21 알림"):
    q=urllib.request.Request(NTFY,json.dumps(dict(topic=topic,title=title,message=body)).encode(),{"Content-Type":"application/json"})
    try:urllib.request.urlopen(q,timeout=10).close();return True
    except OSError as e:print("  휴대폰 알림 실패:",e);return False

def candidates():
    HOME.mkdir(parents=True,exist_ok=True);cache=HOME/"후보.json"
    try:
        with urllib.request.urlopen(LIST_URL,timeout=15) as r:cache.write_bytes(r.read())
    except OSError as e:print("후보 목록을 새로 받지 못해 저장된 목록을 씁니다:",e)
    out={};week=None
    if cache.exists():
        d=json.loads(cache.read_text(encoding="utf-8"));week=d.get("week")
        for k,label in LISTS.items():
            for x in d.get(k) or []:out.setdefault(code_of(x["code"]),(x["name"],label))
    mine=HOME/"내종목.txt"
    if not mine.exists():mine.write_text("# 한 줄에 하나씩: 종목코드 이름   (예: 005930 삼성전자)\n",encoding="utf-8-sig")
    for line in mine.read_text(encoding="utf-8-sig").splitlines():
        m=re.match(r"\s*([0-9A-Z]{6})\s+(\S.*)",line)
        if m:out.setdefault(m[1],(m[2].strip(),"내 종목"))
    return out,week

def settings():
    HOME.mkdir(parents=True,exist_ok=True);p=HOME/"설정.json"
    if p.exists():return json.loads(p.read_text(encoding="utf-8"))
    print("처음 한 번만 입력합니다. 붙여 넣어도 화면에는 보이지 않습니다.")
    s=dict(appkey=getpass.getpass("키움 앱키(App Key): ").strip(),secretkey=getpass.getpass("키움 시크릿키(Secret Key): ").strip(),topic="w21-"+secrets.token_hex(10))
    Kiwoom(s["appkey"],s["secretkey"]).login()          # save only keys that work
    p.write_text(json.dumps(s),encoding="utf-8")
    try:p.chmod(0o600)
    except OSError:pass
    print("\n휴대폰에 ntfy 앱을 깔고, 아래 이름을 구독하세요. 이 이름은 남에게 알려 주지 마세요.\n\n   ",s["topic"],"\n");return s

def save(events,day):
    if not events:return
    p=HOME/"기록"/f"{day}.csv";p.parent.mkdir(exist_ok=True);old=[]
    if p.exists():
        with p.open(encoding="utf-8-sig",newline="") as f:old=list(csv.DictReader(f))
    keys={(e["kind"],e["code"],e["time"]) for e in events};t=p.with_suffix(".tmp")
    with t.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,FIELDS,extrasaction="ignore");w.writeheader();w.writerows([x for x in old if (x["kind"],x["code"],x["time"]) not in keys]+events)
    os.replace(t,p)

def summary():
    rows=[]
    for p in sorted((HOME/"기록").glob("*.csv")):
        with p.open(encoding="utf-8-sig",newline="") as f:rows+=list(csv.DictReader(f))
    seen=set();out={}
    rows=[r for r in rows if not ((r["date"],r["kind"],r["code"]) in seen or seen.add((r["date"],r["kind"],r["code"])))]   # restart the same day: first only
    for k,label in (("ALERT","알림 (순위+거래량)"),("RANK","순위만"),("BURST","거래량만"),("CONTROL","비교: 우리 후보 아님")):
        v=[r for r in rows if r["kind"]==k];out[k]={}
        print(f"\n{label}: {len(v)}건")
        for f,t in (("p10","10분 뒤"),("p30","30분 뒤"),("close","장 마감")):
            n=[float(r[f])/float(r["entry"])*(1-COST)-1 for r in v if r[f] and r["entry"]]
            if n:out[k][f]=(len(n),sum(n)/len(n));print(f"  {t}: {len(n)}건, 평균 {100*sum(n)/len(n):+.2f}%, 이익 {100*sum(x>0 for x in n)/len(n):.0f}%  (비용 0.5% 뺌)")
    print("\n알림이 100건 넘게 쌓이기 전에는 판단하지 않습니다.");return out

def main():
    if "--summary" in sys.argv:return summary()
    s=settings()
    if "--test" in sys.argv:return print("휴대폰으로 시험 알림을 보냈습니다." if push(s["topic"],"시험 알림입니다. 이 글이 보이면 성공입니다.") else "실패했습니다.")
    k=Kiwoom(s["appkey"],s["secretkey"]);k.login();cand,week=candidates();eng=Engine(cand)
    print(f"조회 전용으로 시작합니다. 후보 {len(cand)}종목 (주: {week}): "+", ".join(n for n,_ in cand.values()))
    if not week or (datetime.now(KST).date()-datetime.fromisoformat(week).date()).days>10:print("주의: 후보 목록이 오래됐습니다.")
    while True:
        now=datetime.now(KST);m=now.hour*60+now.minute
        if now.weekday()>4 or m>=15*60+33:break
        if m<9*60:time.sleep(20);continue
        try:
            r=k.ranking() if m<15*60+20 else {};time.sleep(.3);q=k.quotes(eng.watch())
            for e in eng.step(now,r,q):print("\a"+now.strftime("%H:%M:%S"),text(e).replace("\n"," | "));push(s["topic"],text(e))
            save(eng.events,now.date());print(now.strftime("\r%H:%M:%S")+f" 확인 중, 순위 {len(r)}종목, 기록 {len(eng.events)}건 ",end="",flush=True)
        except (OSError,ValueError) as e:print("\n잠시 뒤 다시 합니다:",e)
        time.sleep(max(1,POLL-(datetime.now(KST)-now).total_seconds()))
    print("\n장이 끝났습니다.");summary()
if __name__=="__main__":
    try:main()
    except KeyboardInterrupt:print("\n멈췄습니다.")
    except (OSError,PermissionError) as e:print("\n오류:",e)
