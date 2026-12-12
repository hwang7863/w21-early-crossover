import json,unittest
from datetime import date,timedelta
from pathlib import Path
from research import exploratory_breakout as eb

def series(name):
    raw=json.loads((Path(__file__).parent/"fixtures"/"owner_daily.json").read_text())[name]
    s=[dict(date=date.fromisoformat(x["date"]),**{k:float(x[k]) for k in ("open","high","low","close","turnover")}) for x in raw]
    # earlier history: a high (both fell ~77%) and ordinary sessions so a 20-session turnover base exists
    pad=[dict(s[0],date=s[0]["date"]-timedelta(days=30-i),turnover=sum(x["turnover"] for x in s[:15])/15) for i in range(15)]
    pad[0]=dict(pad[0],high=s[0]["high"]*3)
    return pad+s

class TestOwnerExamples(unittest.TestCase):
    def check(self,name,owner_price):
        s=series(name)
        trig=[t for t in eb.triggers(s,first="2026-11-01")][0]
        self.assertEqual(str(s[trig["index"]]["date"]),"2026-11-24")
        k,entry=eb.fill(s,trig["index"],trig["box_high"]*eb.LIMIT)
        self.assertLess(abs(entry/owner_price-1),.02)
        return s,trig,k,entry
    def test_hanguk_pim(self):
        s,trig,k,entry=self.check("한국피아이엠",49350)
        self.assertEqual(str(s[k]["date"]),"2026-11-24")
    def test_hygen(self):
        s,trig,k,entry=self.check("하이젠알앤엠",18000)
        self.assertEqual(str(s[k]["date"]),"2026-11-26")

class TestSimulate(unittest.TestCase):
    def test_target_and_weekly_stop(self):
        cal=[date(2024,1,1)+timedelta(days=i) for i in range(60) if (date(2024,1,1)+timedelta(days=i)).weekday()<5]
        pos={d:i for i,d in enumerate(cal)}
        up=[dict(date=d,open=100,high=100+i*3,low=99,close=100+i*2,turnover=1) for i,d in enumerate(cal)]
        self.assertEqual(eb.simulate(up,0,100,None,pos,cal)["reason"],"target")
        down=[dict(date=d,open=100-i*2,high=101-i*2,low=99-i*2,close=100-i*2,turnover=1) for i,d in enumerate(cal)]
        r=eb.simulate(down,0,100,("weekly",.07),pos,cal)
        self.assertEqual(r["reason"],"weekly_stop")
        self.assertEqual(eb.simulate(down,0,100,("daily",.05),pos,cal)["reason"],"stop")
if __name__=="__main__":unittest.main()

class TestWeeklyShape(unittest.TestCase):
    def bars(self,closes):
        from datetime import date,timedelta
        return [dict(week=date(2025,1,3)+timedelta(days=7*k),close=c,high=c,low=c,turnover=1.0) for k,c in enumerate(closes)]
    def test_flat_bottom_then_narrowing(self):
        from research.exploratory_breakout import shape_at
        closes=[200-5*k for k in range(20)]+[100]*8+[104,110,118]
        b=self.bars(closes);self.assertTrue(shape_at(b,b[-1]["week"]))
    def test_still_falling_is_not_shape(self):
        from research.exploratory_breakout import shape_at
        closes=[300-6*k for k in range(31)]
        b=self.bars(closes);self.assertFalse(shape_at(b,b[-1]["week"]))
    def test_short_history_none(self):
        from research.exploratory_breakout import shape_at
        b=self.bars([100]*10);self.assertIsNone(shape_at(b,b[-1]["week"]))

class TestSequential(unittest.TestCase):
    def test_one_position_at_a_time(self):
        from datetime import date,timedelta
        from research.exploratory_breakout import sequential
        cal=[date(2024,1,1)+timedelta(days=i) for i in range(30)]
        ev=lambda d,n,s:dict(entry_date=str(cal[d]),surge=3,name="x",outcomes={"t20_w10":dict(status="measured",net=n,sessions=s)})
        r=sequential([ev(0,.2,5),ev(3,-.1,2),ev(6,-.1,2)],cal)
        self.assertEqual(r["trades"],2);self.assertAlmostEqual(r["final_multiple"],1.2*0.9)
        self.assertAlmostEqual(r["max_drawdown"],.1)

class TestBottomShape(unittest.TestCase):
    def bars(self,closes):
        from datetime import date,timedelta
        return [dict(week=date(2025,1,3)+timedelta(days=7*k),close=c,high=c,low=c,turnover=1.0) for k,c in enumerate(closes)]
    def test_bottom_flat_passes(self):
        from research.exploratory_breakout import bottom_shape_at
        b=self.bars([200-5*k for k in range(20)]+[100]*8+[104,110,118])
        self.assertTrue(bottom_shape_at(b,b[-1]["week"]))
    def test_plateau_after_rise_fails(self):
        from research.exploratory_breakout import bottom_shape_at,shape_at
        closes=[100]*14+[100+8*k for k in range(1,9)]+[164]*7+[166,170,176]
        b=self.bars(closes)
        if shape_at(b,b[-1]["week"]):self.assertFalse(bottom_shape_at(b,b[-1]["week"]))
        else:self.assertFalse(bottom_shape_at(b,b[-1]["week"]) or False)
