import json,tempfile,unittest
from pathlib import Path
from research import forward_log as f
class T(unittest.TestCase):
    def test_theme_list_signal_date_not_before_list(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.json";p.write_text(json.dumps(dict(checked_at_utc="2026-12-20T01:00:00+00:00",week="2026-12-18",
                short_list=[dict(code="KOSPI:1",name="가")])));old=f.THEME_PICK;f.THEME_PICK=p
            try:s=f.theme_list_signals({})
            finally:f.THEME_PICK=old
        self.assertEqual(s[0]["signal_date"],"2026-12-20");self.assertEqual(s[0]["rule"],"researcher_theme_list")
    def test_rejects(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"o.json";p.write_text(json.dumps(dict(picks=[],rejections=[dict(name="가",rejected_on="2026-12-19",owner_words="w")])))
            old=f.OWNER_PICKS;f.OWNER_PICKS=p
            try:s=f.owner_reject_signals({"KOSPI:1":"가"})
            finally:f.OWNER_PICKS=old
        self.assertEqual((s[0]["rule"],s[0]["code"],s[0]["signal_date"]),("owner_reject","KOSPI:1","2026-12-19"))
    def test_minervini(self):
        from datetime import date,timedelta
        lw=date(2026,12,25);weeks=[lw-timedelta(days=7*(70-k)) for k in range(71)]
        def bars(up):
            out=[]
            for k,w in enumerate(weeks):
                c=(100+k*up) if k<70 else (100+69*up)*1.08
                out.append(dict(week=w,open=c,high=c*1.01,low=c*.99,close=c,turnover=1e10*(3 if k==70 else 1)))
            return out
        days=[lw-timedelta(days=k) for k in range(80,-1,-1)]
        daily=lambda c0:[dict(date=d,open=c0,high=c0,low=c0,close=c0*(1+.001*(k%3)),turnover=5e9,listed_shares=1e8) for k,d in enumerate(days)]
        b={"KOSPI:A0":bars(2),"KOSPI:B0":bars(.1)}
        by={"KOSPI:A0":daily(5000),"KOSPI:B0":daily(5000)}
        s=f.minervini_signals(b,by,{"KOSPI:A0":"가","KOSPI:B0":"나"},lw,lambda c,w:{})
        self.assertEqual([x["name"] for x in s if x["rule"]=="minervini_breakout"],["가"])
        self.assertEqual([x["rule"] for x in s],["minervini_breakout"]+(["hw520"] if s[0]["w21_cross4"] else []))
        self.assertEqual(f.minervini_signals(b,by,{},date(2026,12,18),lambda c,w:{}),[])
    def test_profit_gap_cross(self):
        from datetime import date,timedelta
        from unittest import mock
        lw=date(2027,1,1);weeks=[lw-timedelta(days=7*(70-k)) for k in range(71)]
        bars=[dict(week=w,open=c,high=c*1.01,low=c*.99,close=c,turnover=1e10) for k,w in enumerate(weeks) for c in [120-.5*max(0,k-40) if k<70 else 190]]
        days=[lw-timedelta(days=k) for k in range(80,-1,-1)];daily=[dict(date=d,open=5000,high=5000,low=5000,close=5000*(1+.001*(k%3)),turnover=5e9,listed_shares=1e8) for k,d in enumerate(days)]
        q=dict(ttm=1e11,ttm0=2e10,q=3e10,q0=1e10);C="KOSPI:A0";n={C:"가나전자"}
        run=lambda profit,d=daily,w=lw,names=n:[x for x in f.minervini_signals({C:bars},{C:d},names,w,lambda c,ww:{},profit) if x["rule"]=="profit_gap_cross"]
        s=run(lambda c,w:q if (c,w)==("A0","2027-01-01") else None);self.assertEqual(len(s),1);self.assertAlmostEqual(s[0]["profit_growth"],4);self.assertAlmostEqual(s[0]["cap_to_profit"],5.01,1)
        self.assertEqual(run(None),[]);self.assertEqual(run(lambda c,w:None),[]);self.assertEqual(run(lambda c,w:dict(q,ttm=2.1e10)),[]);self.assertEqual(run(lambda c,w:q,names={C:"가나증권"}),[])
        split=[dict(x,close=x["close"]*5) if k<40 else x for k,x in enumerate(daily)];self.assertEqual(run(lambda c,w:q,split),[])
        with mock.patch.object(f,"PROFIT_GAP_START","2027-01-08"):self.assertEqual(run(lambda c,w:q),[])
    def test_share_shrink(self):
        from datetime import date,timedelta
        lw=date(2027,1,1);weeks=[lw-timedelta(days=7*(70-k)) for k in range(71)];C="KOSPI:A0"
        bars=[dict(week=w,open=100,high=101,low=99,close=100,turnover=1e10) for w in weeks]
        def run(now,w=lw,profit=lambda c,w:None,after=0):
            n=140;d=[dict(date=lw-timedelta(days=n-1-k),open=5000,high=5000,low=5000,close=5000*(1+.001*(k%3)),turnover=5e9,listed_shares=1e8 if k<60 else 1e8*now) for k in range(n)]
            d+=[dict(d[-1],date=lw+timedelta(days=3),listed_shares=1)]*after
            return [x for x in f.minervini_signals({C:bars},{C:d},{C:"가"},w,lambda c,ww:{},profit) if x["rule"]=="share_shrink"]
        s=run(.97);self.assertEqual(len(s),1);self.assertAlmostEqual(s[0]["share_change"],-.03);self.assertEqual(run(.97,after=1),s)
        self.assertEqual(run(1),[]);self.assertEqual(run(.998),[]);self.assertEqual(run(.5),[]);self.assertEqual(run(.97,profit=None),[])
        self.assertIsNone(f.share_change([dict(listed_shares=1)]*125))
class Mix(unittest.TestCase):
    def test_the_two_mixed_rules(self):
        from datetime import date,timedelta
        from unittest import mock
        lw=date(2027,1,1);C="KOSPI:A0";weeks=[lw-timedelta(days=7*(70-k)) for k in range(71)]
        mk=lambda f:[dict(week=w,open=c,high=c*1.01,low=c*.99,close=c,turnover=1e10) for k,w in enumerate(weeks) for c in [f(k)]]
        rest=mk(lambda k:120 if k<=40 else 95 if k<=50 else 135-1.5*(k-51) if k<70 else 190)   # base, peak in week 51, settles, then crosses
        falling=mk(lambda k:120-.5*max(0,k-40) if k<70 else 190)                               # no rest after a peak
        daily=[dict(date=lw-timedelta(days=80-k),open=5000,high=5000,low=5000,close=5000*(1+.001*(k%3)),turnover=5e9,listed_shares=1e8) for k in range(81)]
        q=dict(ttm=1e11,ttm0=2e10,q=3e10,q0=1e10);good=dict(operating_growth_yoy=.5)
        def run(peers=.1,e=good,profit=q,w=lw,look=True,bars=rest):
            with mock.patch.object(f,"theme_flow",lambda b,wk:(lambda c:peers)):
                return {x["rule"] for x in f.minervini_signals({C:bars},{C:daily},{C:"가"},w,lambda c,ww:{},lambda c,d:profit,(lambda c,d:e) if look else None) if x["rule"].startswith("mix_")}
        a,b="mix_recent_theme_gap","mix_cross_earn_theme_calm"
        self.assertEqual(run(),{a,b});self.assertEqual(run(peers=0),set());self.assertEqual(run(e=None),{a});self.assertEqual(run(profit=None),{b});self.assertEqual(run(look=False),set());self.assertEqual(run(bars=falling),{b})
        with mock.patch.object(f,"ALL_MIX_START","2027-01-08"):self.assertEqual(run(),set())
    def test_theme_flow_is_the_median_of_the_peers(self):
        from datetime import date,timedelta
        import random
        rng=random.Random(1);weeks=[date(2027,1,1)-timedelta(days=7*(59-k)) for k in range(60)];bars={}
        for n in range(24):
            c=100;bars[f"K:{n}"]=[]
            for w in weeks:c*=1.01+rng.gauss(0,.002);bars[f"K:{n}"].append(dict(week=w,close=c,turnover=1e11))
        g=f.theme_flow(bars,weeks[-1]);self.assertAlmostEqual(g("K:3"),1.01**8-1,2);self.assertEqual(g("K:99"),0.0);self.assertEqual(f.theme_flow(bars,date(2027,1,8))("K:3"),0.0)
if __name__=="__main__":unittest.main()
