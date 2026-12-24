import unittest, tempfile, pathlib, json, types
from test_adaptive import a

class Calibration(unittest.TestCase):
    def simulate(self, fault="", direction="-"):
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)/"run.txt"
            args=types.SimpleNamespace(direction=direction,speed=None,span_deg=340,
                cross_tolerance_deg=12,start_deg=180,repeats=3)
            calls=[]
            def command(cmd,require_ok=False):
                if cmd=="check": return []
                _,delta,v,t=cmd.split()
                n=int(delta)
                calls.append(n)
                gate=16*((int(v)-400)//200+1)
                sent=a.pulses(180 if len(calls)==1 else 340)
                base={800:18,1200:32,1600:46}[int(v)]
                end=0 if n<0 else 8
                reason="SG_ZERO" if not end else "SG_LOW"
                if len(calls)==2:
                    if fault=="early": sent-=500
                    if fault=="limit": reason="PULSE_LIMIT"
                    if fault=="margin": base=12
                if fault=="validate" and len(calls)==20: sent-=60
                data=[f"{i*100};{i};{i+5};{base};RUN" for i in range(gate,sent-16,16)]
                data.append(f"{sent*100};{sent-5};{sent};{end};RUN")
                rows=[f"stop={reason} completed={sent} limit={abs(n)}",
                      "stage=OK GSTAT=0x00",f"start_DIR={int(n>0)}",
                      f"gate={gate} current_ma=300 ramp=200 confirm=1 threshold={t}",
                      f"motion_delta={n} pps={v} samples={len(data)}",
                      f"decision_step={sent} extra_after_decision=0"]
                if fault=="dir": rows[2]="start_DIR=1"
                if fault=="missing": data.pop(1)
                return rows+data
            dest=path.with_suffix(".candidate.json")
            if fault and fault!="margin":
                with self.assertRaises(a.StopSeries): a.calibrate(command,print_none,args,path)
                self.assertFalse(dest.exists())
                self.assertLessEqual(len(calls),20 if fault=="validate" else 2)
            else:
                a.calibrate(command,print_none,args,path)
                r=json.loads(dest.read_text())
                self.assertEqual(len(calls),25)
                self.assertTrue(all(x*y<0 for x,y in zip(calls,calls[1:])))
                self.assertEqual(r["selected"]["pps"],1600)
                self.assertEqual(len(r["candidates"]),2 if fault else 3)
                self.assertEqual([x["threshold"] for x in r["runs"][-6:]],
                                 ([13,11] if direction=="-" else [11,13])*3)

    def test_both(self):
        for d in "+-": self.simulate(direction=d)
    def test_skip(self): self.simulate("margin")
    def test_abort(self):
        for case in ["early","dir","missing","limit","validate"]:
            with self.subTest(case=case): self.simulate(case)

def print_none(s): pass

class Travel(unittest.TestCase):
    def test_separate(self):
        groups={1:[dict(deg=x) for x in [328.72,324.79,327.15]],-1:[dict(deg=333.34)]}
        self.assertEqual(a.check_travel(groups)[1],327.15)
    def test_limits(self):
        for plus in ([326,333],[324,324]):
            with self.assertRaises(a.StopSeries):
                a.check_travel({1:[dict(deg=x) for x in plus],-1:[dict(deg=333.34)]})
