"""Simulated serial replies; no real motor or COM port."""
import importlib.util
import pathlib
import unittest
from collections import Counter

root=pathlib.Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("autobench",root/"scripts/auto-stallguard.py")
a=importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


def fake_reply(stop, sent, limit, threshold=15):
    last_sg = 2*threshold if stop == "SG_LOW" else 60
    return [f"stop={stop} completed={sent} limit={limit} valid=20 free_min=60 next_seek=allowed-once",
            "stage=OK IOIN=0x21000041 DRV_STATUS=0x40080000 GSTAT=0x01"] + [
            f"{1000*j};{j};{j+3};60;RUN" for j in range(120, sent-5, 20)] + [
            f"90000;{sent-4};{sent};{last_sg};RUN"]


class Auto(unittest.TestCase):
    def simulate(self, direction, fail=None, profile="mixed"):
        calls=[]; traces=[]; probes=0; released=None
        def command(cmd, require_ok=False):
            nonlocal probes,released
            calls.append(cmd)
            if cmd == "check":
                return ["UART OK. Outputs disabled."]
            kind,delta,speed,th=cmd.split()
            n=abs(int(delta))
            if kind=="free":
                released=n
                return fake_reply("PULSE_LIMIT",n,n)
            probes+=1
            if fail and probes==fail:
                return fake_reply("PULSE_LIMIT",n,n)
            expected=180 if probes==1 else 340 if released is None else released/a.STEPS_PER_DEG
            released=None
            return fake_reply("SG_LOW",a.pulses(expected),n,int(th))
        if fail:
            with self.assertRaises(a.StopSeries):
                a.run_series(command,traces.append,340,180,5,direction,profile=profile)
            self.assertEqual(probes,fail)
        else:
            a.run_series(command,traces.append,340,180,5,direction,profile=profile)
            motions=[x.split() for x in calls if x.startswith("probe ")]
            self.assertEqual(len(motions),12)
            self.assertEqual(Counter((int(x[1])>0,x[2]) for x in motions),
                             ({(s,"1600"):6 for s in (False,True)} if profile=="reference"
                              else {(s,v):2 for s in (False,True) for v in ("800","1200","1600")}))
            self.assertEqual(sum(x.startswith("free ") for x in calls),8)
            self.assertTrue(traces[-1].startswith("SERIES COMPLETE"))
        return calls

    def test_both_start_directions(self):
        for d in (-1,1):
            self.simulate(d)

    def test_every_trial_failure_stops(self):
        for n in range(1,13):
            self.simulate(1,n)

    def test_reference(self):
        for d in (-1,1):
            self.simulate(d,profile="reference")
            for n in range(1,13):
                self.simulate(d,n,profile="reference")

    def test_invalid_stops(self):
        for stop in ("PULSE_LIMIT","SG_ZERO","DRIVER_OR_UART_FAULT","TIME_LIMIT","ABORT"):
            with self.assertRaises(a.StopSeries):
                a.validate_probe(fake_reply(stop,500,550),450,550,15)
        with self.assertRaises(a.StopSeries):
            a.validate_probe(fake_reply("SG_LOW",420,550),450,550,15)
        with self.assertRaises(a.StopSeries):
            a.validate_probe(fake_reply("SG_LOW",500,550)[0:2],450,550,15)
        with self.assertRaises(a.StopSeries):
            a.validate_release(fake_reply("SG_LOW",500,550),550)


if __name__=="__main__":
    unittest.main(verbosity=2)
