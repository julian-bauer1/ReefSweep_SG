"""Simulated motion and replay of real captured logs; not hardware."""
import importlib.util
import pathlib
import unittest
from collections import Counter

root=pathlib.Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("autobench",root/"scripts/auto-stallguard.py")
a=importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)

class Motor:
    def __init__(self, sign=1, mode="ok"):
        self.span=a.pulses(340)
        self.x=self.span-a.pulses(180) if sign==1 else a.pulses(180)
        self.mode=mode
        self.commands=[]
        self.ref_failure=False
        self.trial_failures=0

    def command(self, cmd, require_ok=False):
        self.commands.append(cmd)
        if cmd=="check":
            return ["UART OK. Outputs disabled."]
        kind, delta, speed, th=cmd.split()
        delta,speed,th=map(int,(delta,speed,th))
        sign=1 if delta>0 else -1
        limit=abs(delta)
        distance=self.span-self.x if sign==1 else self.x
        base={800:18,1200:32,1600:48}[speed]
        stop="PULSE_LIMIT"
        sent=limit
        final=base
        if kind=="free":
            assert distance>=limit,(self.x,cmd,distance)
        else:
            assert limit>=distance, (self.x, cmd, distance)
            if self.mode=="hard" and speed==1200:
                stop="DRIVER_OR_UART_FAULT"
                sent=distance//2
            elif speed==1200 and self.mode=="early" and not self.trial_failures:
                self.trial_failures+=1
                stop="SG_LOW";sent=distance//2;final=18
            elif speed==1200 and (self.mode in ("miss","recoveryfail") or self.mode=="learn" and th==9):
                self.trial_failures+=1
                if self.mode=="learn":final=24
                if self.mode=="recoveryfail":self.ref_failure=True
            elif self.ref_failure:
                stop="PULSE_LIMIT"
            else:
                stop="SG_LOW";sent=distance;final=2*th
        self.x=max(0,min(self.span,self.x+sign*sent))
        lines=[f"stop={stop} completed={sent} limit={limit} valid=20 free_min={base} next_seek=allowed-once",
               "stage=OK IOIN=0x21000041 DRV_STATUS=0x40080000 GSTAT=0x01"]
        for j in range(120,sent-5,20):
            sg=final if j>=distance-a.pulses(2) and stop=="PULSE_LIMIT" else base
            lines.append(f"{j*1000};{j};{j+3};{sg};RUN")
        lines.append(f"{sent*1000};{sent-4};{sent};{final};RUN")
        return lines

class Adaptive(unittest.TestCase):
    def series(self,direction,mode):
        m=Motor(direction,mode)
        logs=[]
        a.run_adaptive(m.command,logs.append,340,180,5,direction)
        self.assertIn("SERIES COMPLETE", "\n".join(logs))
        rows=[l for l in logs if l.startswith("BLOCK dir")]
        return m,logs,rows

    def test_all_success(self):
        for d in (-1,1):
            m,logs,rows=self.series(d,"ok")
            self.assertEqual(len(rows),6)
            self.assertTrue(all("n=3 CANDIDATE=3" in row for row in rows))
            self.assertEqual(sum(cmd.startswith("probe ") for cmd in m.commands),20)

    def test_misses_continue_and_recover(self):
        for d in (-1,1):
            m,logs,rows=self.series(d,"miss")
            self.assertEqual(m.trial_failures,6)
            self.assertEqual(sum(l.startswith("RECOVERY ") for l in logs),6)
            self.assertEqual(sum("pps=1200 SGTHRS=9 n=3 CANDIDATE=0 MISS=3" in l for l in rows),2)
            self.assertTrue(any("pps=800" in r for r in rows))
            for i,cmd in enumerate(m.commands):
                if cmd.startswith("probe ") and " 1200 " in cmd:
                    sign=1 if int(cmd.split()[1])>0 else -1
                    self.assertEqual(m.commands[i+1],"check")
                    self.assertEqual(m.commands[i+2],f"free {-sign*a.pulses(45)} 1600 15")

    def test_learning_bounded(self):
        m,logs,rows=self.series(1,"learn")
        self.assertEqual(sum(l.startswith("LEARN dir=") for l in logs),2)
        self.assertEqual(sum("pps=1200 SGTHRS=12 n=3 CANDIDATE=3" in l for l in rows),2)
        self.assertEqual(len(rows),8)

    def test_early_reacquire(self):
        m,logs,rows=self.series(1,"early")
        self.assertTrue(any("EARLY=1" in l for l in rows))
        self.assertEqual(sum(l.startswith("RECOVERY ") for l in logs),1)

    def test_hard_fault_and_failed_recovery_abort(self):
        for mode in ("hard","recoveryfail"):
            m=Motor(1,mode);logs=[]
            with self.assertRaises(a.StopSeries):
                a.run_adaptive(m.command,logs.append,340,180,5)
            self.assertFalse(any("SERIES COMPLETE" in l for l in logs))
            self.assertFalse(any(" 800 " in cmd for cmd in m.commands))
            self.assertTrue(m.commands[-1].startswith("probe "))
            if mode=="hard":
                self.assertFalse(any(l.startswith("RECOVERY ") for l in logs))
            else:
                self.assertEqual(sum(l.startswith("RECOVERY ") for l in logs),1)

if __name__=="__main__":
    unittest.main(verbosity=2)
