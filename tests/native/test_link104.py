import io, unittest, pathlib, sys
from contextlib import redirect_stdout
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/"scripts"))
import cal104

class Port:
    def __init__(self,fault):
        self.sent=[]
        self.rows=["SGbench 1.0.4 | D1 mini","READY","UART OK. Outputs disabled.","READY"]
        for i in range(13):
            self.rows.extend([f"RUN {i} delta={3200 if i%2 else -3200} threshold=5 stop=SG_LOW sent=2900 sg=10 floor=18 samples=1 hold_cs=3",
                f"{i};4200000;2893;2900;10;1",
                f"NEXT {i}" if i<12 else "BENCH_CANDIDATE neg=2900 pos=2900 sg_neg=5 sg_pos=5"])
        self.rows.append("READY")
        if fault:self.rows[6]=fault
    def write(self,b):self.sent.append(b)
    def readline(self,n):return (self.rows.pop(0)+"\n").encode()

class Link(unittest.TestCase):
    def test_ack(self):
        for fault in ["","FAIL ACK_OR_HOLD","NEXT 1","RESET"]:
            port=Port(fault)
            with redirect_stdout(io.StringIO()):
                if fault:
                    with self.assertRaises(ValueError):cal104.series(port,io.StringIO(),io.StringIO())
                    self.assertEqual(len(port.sent),3)
                else:
                    cal104.series(port,io.StringIO(),io.StringIO())
                    self.assertEqual(port.sent[3:],[f"ACK {i}\n".encode() for i in range(12)])
