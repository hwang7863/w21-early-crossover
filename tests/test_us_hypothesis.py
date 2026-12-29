import json,os,random,tempfile,unittest
from datetime import date,timedelta
from pathlib import Path
from unittest import mock
from research import us_hypothesis as m
from research import exploratory_discovery as dsc
D=[x for k in range(1400) for x in [date(2013,1,1)+timedelta(days=k)] if x.weekday()<5]
def write(p,seed,price=50.,vol=1e6):
    r=random.Random(seed);p.parent.mkdir(parents=True,exist_ok=True);c=price;L=["<TICKER>,<PER>,<DATE>,<TIME>,<OPEN>,<HIGH>,<LOW>,<CLOSE>,<VOL>,<OPENINT>"]
    for d in D:
        o=c*(1+r.gauss(0,.004));c=o*(1+r.gauss(.0003,.02));L.append(f"X.US,D,{d:%Y%m%d},000000,{o:.4f},{max(o,c)*1.005:.4f},{min(o,c)*.995:.4f},{c:.4f},{vol:.0f},0")
    p.write_text("\n".join(L))
class T(unittest.TestCase):
    def test_tickers(self):
        ok=lambda s:m.common(Path(s))
        self.assertTrue(ok("d/nasdaq stocks/1/aapl.us.txt"));self.assertTrue(ok("d/nasdaq stocks/1/googl.us.txt"))
        for s in("d/nyse stocks/1/bac-l.us.txt","d/nyse stocks/1/abc_a.us.txt","d/nasdaq stocks/1/abcdw.us.txt","d/nasdaq stocks/1/abcdu.us.txt"):self.assertFalse(ok(s))
    def test_end_to_end(self):
        saved=(dsc.week_features,dsc.simulate,dsc.common_share,dsc.LIQ)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for k,n in enumerate(("ibm","ko","ge","jnj","xom","aaa","bbb","ccc")):write(root/"daily/us/nyse stocks/1"/f"{n}.us.txt",k)
            write(root/"daily/us/nyse stocks/1/thin.us.txt",50,vol=1000);write(root/"daily/us/nyse etfs/1/spy.us.txt",51)
            fs=m.files(root);self.assertEqual(len(fs),9)
            cal=m.make_calendar([p for p in fs if p.name[:3] in("ibm","ko.","ge.","jnj","xom")]);self.assertEqual(cal,D)
            try:
                m.init(cal);rows=[r for p in fs for r in m.work(p)]
            finally:dsc.week_features,dsc.simulate,dsc.common_share,dsc.LIQ=saved
        self.assertTrue(rows);self.assertNotIn("US:THIN",{r["code"] for r in rows})
        with mock.patch.object(m.nr,"BOOT",50),mock.patch.object(m.one,"RUNS",20):d=m.evaluate(rows)
        self.assertEqual(d["house_mismatch"],0);self.assertAlmostEqual(d["results"]["ALL"]["both"]["mean_excess"],0);self.assertEqual(set(d["verdict"]),set(m.JUDGED));json.dumps(d)
        self.assertTrue(all(r["entry"]>r["week"] for r in rows))
if __name__=="__main__":unittest.main()
