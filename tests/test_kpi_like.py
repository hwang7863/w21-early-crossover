import unittest,random
from datetime import date,timedelta
from research import exploratory_kpi_like as k

def bars(n=120,seed=0):
    rng=random.Random(seed);s=[];p=100.0;d=date(2021,1,4)
    for i in range(n):
        p*=1+rng.gauss(0,.01)
        s.append(dict(code="KOSDAQ:000010",date=d,open=p,high=p*1.01,low=p*.99,close=p,turnover=1e9))
        d+=timedelta(days=1)
    return s

class T(unittest.TestCase):
    def test_features_known_at_close(self):
        s=bars();t=100
        tr=dict(surge=5.0,box_high=s[t-1]["high"],box_low=s[t-5]["low"],drawdown=.5)
        f=k.trigger_features(s,t,tr);g=k.trigger_features(s[:t+2]+[dict(s[t+1],close=1e9)]*5,t,tr)
        self.assertEqual(f,g)                      # later bars do not change the features
        self.assertTrue(set(k.FEATURES)-{"turnover_rank"}<=set(f))
    def test_discover_uses_given_features(self):
        rng=random.Random(2);rows=[]
        for i in range(2000):
            r={f:rng.random() for f in k.FEATURES};r["week"]=f"w{i%80}";r["entry"]="2021-01-01"
            r["excess"]=(0.05 if r["log_turnover"]>0.6 else 0)+rng.gauss(0,.05);r["net"]=r["excess"];rows.append(r)
        cuts,chosen,_=k.dsc.discover(rows,features=k.FEATURES,min_n=k.MIN_N)
        self.assertIn("log_turnover",{f for f,_ in chosen[0]["rule"]})
