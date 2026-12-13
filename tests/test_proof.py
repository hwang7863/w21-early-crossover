import unittest
from research import exploratory_proof as pf

def ev(d,pat,net,kind="leader",exit_d=None):
    return dict(entry_date=d,exit_date=exit_d or d,pattern=pat,kind=kind,attention=False,earnings=None,index_above_ma100=None,volume_rebound=False,
        outcomes={"t20_w7":dict(status="measured",net=net,sessions=5),"t20_w10":dict(status="measured",net=net,sessions=5)})

class TestProof(unittest.TestCase):
    def test_rule_menu(self):
        r=pf.rules();self.assertEqual(len(r),2*(1+5+10+10)*2)
    def test_walk_forward_uses_only_past(self):
        evs=[ev(f"2023-0{1+i%9}-01","uptrend_rebreak",.05) for i in range(40)]+[ev(f"2023-0{1+i%9}-01","bottom_first",-.05) for i in range(40)]
        evs+=[ev("2024-03-01","uptrend_rebreak",-.1),ev("2024-03-01","bottom_first",.2)]
        chosen,oos=pf.walk_forward(evs,pf.rules())
        self.assertEqual(chosen[0]["rule"]["pattern"],"uptrend_rebreak")
        self.assertTrue(all(e["entry_date"].startswith("2024") for e in oos))
    def test_train_excludes_unfinished(self):
        evs=[ev("2023-12-20","uptrend_rebreak",.5,exit_d="2024-01-10") for _ in range(40)]
        chosen,_=pf.walk_forward(evs,pf.rules())
        self.assertNotIn(2024,[c["year"] for c in chosen])
if __name__=="__main__":unittest.main()
