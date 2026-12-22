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
if __name__=="__main__":unittest.main()
