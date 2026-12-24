import unittest
from test_adaptive import a,Motor

class ZeroMotor(Motor):
    def command(self,cmd,require_ok=False):
        rows=super().command(cmd,require_ok)
        if cmd.startswith("probe -") and " 1600 15" in cmd and abs(int(cmd.split()[1]))>2000:
            rows[0]=rows[0].replace("stop=SG_LOW","stop=SG_ZERO")
            rows[-1]=rows[-1].replace(";30;RUN",";0;RUN")
        return rows

class TestFocus(unittest.TestCase):
    def test_confirm_zero_reference(self):
        for accept in (True,False):
            m=ZeroMotor(); logs=[]; calls=[]
            def confirm():
                calls.append(True)
                return accept
            def run():
                a.run_adaptive(m.command,logs.append,340,180,5,repeats=5,speeds=(800,),confirm_zero=confirm,test_overrun=10)
            if accept:
                run()
                self.assertEqual(len([s for s in logs if s.startswith("BLOCK dir")]),2)
                self.assertTrue(all("CANDIDATE=5" in s for s in logs if s.startswith("BLOCK dir")))
                self.assertTrue(any("SERIES COMPLETE" in s for s in logs))
                actual=[abs(int(cmd.split()[1])) for cmd in m.commands if cmd.startswith("probe ") and " 800 5" in cmd]
                expected=[a.pulses(a.pulses(x)/a.STEPS_PER_DEG+10) for x in (45,60,75,45,60)]*2
                self.assertEqual(actual,expected)
                self.assertEqual(abs(int([c for c in m.commands if c.startswith("probe -") and " 1600 15" in c and abs(int(c.split()[1]))>2000][0].split()[1])),a.pulses(352))
            else:
                with self.assertRaises(a.StopSeries):run()
                self.assertTrue(m.commands[-1].startswith("probe -"))
            self.assertEqual(calls,[True])

    def test_limit_rejects_unsafe_parameters(self):
        m=Motor()
        for speeds,extra in [((1600,),10),((800,),15)]:
            with self.assertRaises(a.StopSeries):
                a.run_adaptive(m.command,lambda x:None,340,180,5,speeds=speeds,test_overrun=extra)
        self.assertEqual(m.commands,[])

if __name__=="__main__":unittest.main(verbosity=2)
