"""DESCRIPTIVE, no pass/fail: how soon do the owner's named themes, and the stocks in them, come back? Input research/theme_log.json (one blogger's daily choice of up to
six themes and five names each). Owner, 2026-12-28: "2주 또는 3주 안에 다시 돌아와서 뜨는 경우가 많지?". Rising themes only (mean of the listed moves > 0).
Return = the next session on which the family is listed again after at least one session off the list. Timing is compared with the same days in random order (keeps how often
each family is listed, removes the timing). A return means "listed again", NOT that buying in between made money: prices are not used here."""
import json,random
from collections import defaultdict
from pathlib import Path
from statistics import mean,median

FAMILY=(("로봇",("로봇",)),("보안·양자",("보안","양자")),("우주항공",("우주",)),("반도체",("반도체",)),("2차전지",("2차전지",)),("태양광·신재생",("태양광","신재생")),("방산",("방산",)),("바이오·의료AI",("바이오","의료AI")),
    ("전력설비",("전력",)),("원전",("원전",)),("통신장비",("통신",)),("자동차",("자동차","현대차")),("희토류",("희토류",)),("보험",("보험",)),("증권",("증권",)),("지주사",("지주",)),("연료전지",("연료전지",)),("초전도체·핵융합",("초전도","핵융합")),
    ("남북경협",("남북",)),("화장품·중국 소비",("중국 소비","화장품","한한령")),("엔터",("엔터",)),("재건",("재건",)),("AI안경",("AI안경",)),("지역화폐",("지역화폐",)),("조선",("조선",)),("항공",("항공주","저가항공","여행","/항공","항공/경영권")),("석유화학",("석유화학",)),("인공지능",("인공지능",)))

def families(name):return {f for f,ks in FAMILY if any(k in name for k in ks)}

def listing(days):
    """[(date, set of rising families, {stock: move})]"""
    out=[]
    for q in days:
        fs=set();st={}
        for t in q["themes"]:
            if mean(x[1] for x in t["stocks"])<=0:continue
            fs|=families(t["theme"])
            for n,v in t["stocks"]:
                if v>0:st[n]=v
        out.append((q["date"],fs,st))
    return out

def gaps(sets):
    """{item: [sessions between listings, only when at least one session was skipped]}"""
    at=defaultdict(list)
    for i,s in enumerate(sets):
        for x in s:at[x].append(i)
    return {x:[b-a for a,b in zip(v,v[1:]) if b-a>1] for x,v in at.items()},at

def returned(sets,horizon):
    """Of listings that ended (not listed next session) with `horizon` sessions still to see: share listed again within it."""
    n=k=0
    for i in range(len(sets)-horizon):
        for x in sets[i]:
            if x in sets[i+1]:continue
            n+=1;k+=any(x in s for s in sets[i+2:i+horizon+1])
    return k,n

def shuffled(sets,horizon,runs=2000,seed=5):
    r=random.Random(seed);v=[]
    for _ in range(runs):
        s=sets[:];r.shuffle(s);k,n=returned(s,horizon);v.append(k/n if n else 0)
    return mean(v)

def main():
    L=listing(json.loads(Path("research/theme_log.json").read_text())["days"]);fam=[x[1] for x in L];st=[set(x[2]) for x in L];g,at=gaps(fam);last=len(L)-1
    print(L[0][0],L[-1][0],len(L))
    for f in sorted(at,key=lambda f:-len(at[f])):print(f,"days",len(at[f]),"first",L[at[f][0]][0],"last",L[at[f][-1]][0],"off for",last-at[f][-1],"gaps",g[f])
    a=[x for v in g.values() for x in v];print("family gaps",len(a),"median",median(a),"max",max(a),{h:sum(x<=h for x in a) for h in(3,5,10,15)})
    for nm,s in(("family",fam),("stock",st)):
        for h in(5,10,15):
            k,n=returned(s,h);print(nm,h,k,n,round(k/n,3),"shuffled",round(shuffled(s,h),3))
    gs,ats=gaps(st);print("stocks",len(ats),"listed twice+",sum(len(v)>1 for v in ats.values()))
    old=[(n,v) for n,v in ats.items() if v[0]<=last-15];b=[(n,[y-v[0] for y in v[1:]]) for n,v in old]
    print("first listed 15+ sessions ago",len(old),"again in 2-4",sum(any(2<=y<=4 for y in w) for _,w in b),"again in 5-15",sum(any(5<=y<=15 for y in w) for _,w in b),"never again to 15",sum(not any(y<=15 for y in w) for _,w in b))
    print("back after 5+ off",sorted((( n,[L[i][0][5:] for i in v]) for n,v in ats.items() if any(x>=5 for x in gs[n])),key=lambda x:-len(x[1])))
if __name__=="__main__":main()
