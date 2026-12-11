import unittest
from datetime import date,timedelta
from research import exploratory_ma_stack as ms

def bars(closes):
    w=date(2022,1,7)
    return [dict(week=w+timedelta(weeks=i),high=c*1.01,low=c*0.99,close=c) for i,c in enumerate(closes)]

class TestStack(unittest.TestCase):
    def test_sequence_fires_in_order_without_lookahead(self):
        closes=[100.0]*20+[100-i*1.5 for i in range(1,41)]+[40,42,45,49,54,60,67,75,84,94,105]
        b=bars(closes)
        sig=ms.stack_signals(b,first="2000-01-01")
        order=[t for w,t,_ in sig]
        self.assertIn("x10",order);self.assertIn("x20",order)
        self.assertLess(order.index("x10"),order.index("x20"))
        if "x60_stack" in order:self.assertLess(order.index("x20"),order.index("x60_stack"))
        # truncating the future must not change earlier signals
        cut=ms.stack_signals(b[:-3],first="2000-01-01")
        self.assertEqual(cut,[s for s in sig if s[0]<=b[-4]["week"]])
    def test_no_bottom_no_signal(self):
        self.assertEqual(ms.stack_signals(bars([100+i*0.5 for i in range(80)]),first="2000-01-01"),[])
if __name__=="__main__":unittest.main()

class TestShape(unittest.TestCase):
    def test_flat_then_break_flags(self):
        closes=[100.0]*20+[100-i*1.5 for i in range(1,31)]+[55]*10+[56,58,62,67,73,80]
        sig=ms.stack_signals(bars(closes),first="2000-01-01")
        x20=[x for w,t,x in sig if t=="x20"][0]
        self.assertTrue(x20["flat_base"]);self.assertTrue(x20["narrowing"])
    def test_v_shape_not_flat(self):
        closes=[100.0]*45+[100-i*3 for i in range(1,21)]+[45,52,60,69,79,90,100]
        sig=ms.stack_signals(bars(closes),first="2000-01-01")
        x20=[x for w,t,x in sig if t=="x20"][0]
        self.assertFalse(x20["flat_base"])
