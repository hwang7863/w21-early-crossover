"""Theme flow board (owner, 2026-12-19: "이런 경제 기조가 있다는 거지 ... 반도체가 많이 떨어져 있고 다시 반등을 조정 중 ...
로봇도 ... 보안주가 더 뜨고"). Descriptive only, no test, no signal. For each basket: equal-weight weekly index from raw KRX
closes (mean of member weekly returns), its 1/4/13-week change, distance from its 52-week high, and whether it is above
its 20-week line. Stage words are plain descriptions: 뜨는 중 (4w>0, 13w>0, above 20w line), 반등 중 (13w<0, 4w>0),
식는 중 (13w>0, 4w<0), 내려가는 중 (4w<0, 13w<0), else 옆걸음. Baskets: the owner's theme screenshots (research/theme_log.json,
names merged by theme) plus leader baskets named here. Screenshot baskets were picked on days they surged, so their
short-term numbers lean upward."""
import json
from collections import defaultdict
from datetime import datetime,timedelta,timezone
from pathlib import Path
from statistics import mean
from .live_scan import load_recent
from .weekly import weekly,week_end

MERGE={"정보보안 / 양자암호":"정보보안","반도체 관련주":"반도체(소형)","반도체":"반도체(소형)"}
SKIP={"개별 이슈"}
LEADERS={"반도체 대장":["삼성전자","SK하이닉스"],"2차전지 대장":["LG에너지솔루션","삼성SDI","에코프로비엠","에코프로","포스코퓨처엠","엘앤에프"],
         "로봇 대장":["레인보우로보틱스","두산로보틱스"],"AI·소프트웨어 대장":["NAVER","카카오"]}

def baskets():
    d=json.loads(Path("research/theme_log.json").read_text());out=defaultdict(set)
    for day in d["days"]:
        for th in day["themes"]:
            if th["theme"] in SKIP:continue
            out[MERGE.get(th["theme"],th["theme"])].update(s for s,_ in th["stocks"])
    for k,v in LEADERS.items():out[k].update(v)
    return {k:sorted(v) for k,v in out.items()}

def stage(c1,c4,c13,above):
    if c4>0 and c13>0 and above:return "뜨는 중"
    if c13<0 and c4>0:return "반등 중"
    if c13>0 and c4<0:return "식는 중"
    if c4<0 and c13<0:return "내려가는 중"
    return "옆걸음"

def index(series_list):
    """series_list: list of weekly close lists aligned on the same weeks (None where missing)."""
    n=len(series_list[0]);idx=[100.0]
    for k in range(1,n):
        r=[s[k]/s[k-1]-1 for s in series_list if s[k] and s[k-1]]
        idx.append(idx[-1]*(1+(mean(r) if r else 0)))
    return idx

def main():
    rows,calendar,names,asof,counts,quality=load_recent(weeks=60)
    for x in rows:
        for k in ("open","high","low","close","turnover"):x[k]=float(x[k])
    lw=week_end(asof if asof.weekday()>=4 else asof-timedelta(days=7))
    bars=weekly(rows,calendar,lw);code_of={v:k for k,v in names.items()}
    weeks=sorted({x["week"] for b in bars.values() for x in b if x["week"]<=lw})[-53:]
    res=[]
    for theme,members in baskets().items():
        ss=[];found=[]
        for n in members:
            c=code_of.get(n)
            if not c or c not in bars:continue
            m={x["week"]:x["close"] for x in bars[c]};ss.append([m.get(w) for w in weeks]);found.append(n)
        if not ss:continue
        ix=index(ss);ma20=mean(ix[-20:]);ch=lambda k:ix[-1]/ix[-1-k]-1
        c1,c4,c13=ch(1),ch(4),ch(13)
        res.append(dict(theme=theme,members=found,missing=[n for n in members if n not in found],week=str(weeks[-1]),
            change_1w=round(c1*100,1),change_4w=round(c4*100,1),change_13w=round(c13*100,1),
            from_52w_high=round((ix[-1]/max(ix)-1)*100,1),above_20w_line=ix[-1]>ma20,stage=stage(c1,c4,c13,ix[-1]>ma20)))
    res.sort(key=lambda r:-r["change_4w"])
    Path("research/status/theme_regime.json").write_text(json.dumps(dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        data_through=str(asof),week=str(lw),themes=res,warning="Descriptive board, no test; raw prices; screenshot baskets lean upward; not a recommendation."),
        ensure_ascii=False,indent=1)+"\n")
    for r in res:print(r)
if __name__=="__main__":main()
