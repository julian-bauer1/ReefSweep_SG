import io,pathlib,sys,unittest
from contextlib import redirect_stdout
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/"scripts"))
import cal105

class SerialStub:
    def __init__(self,length,fault):
        self.sent=[]
        self.rows=["SGbench 1.0.5 | D1 mini","READY","UART OK. Outputs disabled.","READY"]
        for i in range(length):
            phase="INIT" if not i else "TRAIN" if i<length-6 else "VALID"
            delta=3200 if i%2 else -3200
            c=fault if i==1 else ""
            stop="PULSE_LIMIT" if c=="cut" else "SG_LOW"
            self.rows.extend([f"RUN {i} phase={phase} delta={delta} pps=800 hold=1 t=7 stop={stop} sent={3200 if c=='cut' else 2900} n=1 timeout={int(c=='timeout')} bad=0 zero=0",
                f"{i};4200000;2893;2900;10;1"])
            if c=="cut":self.rows.append("CUTOFF us=1 first=3199 last=3200 sg=10")
            self.rows.extend(["stage=OK IOIN=0x21000041 DRV_STATUS=0xc0030000 GSTAT=0x00",
                f"start_IOIN=0x21000041 start_DIR={0 if c=='dir' else i%2}",
                "FAIL DRIVE" if c=="cut" else "DATA min=18 p05=18 event=10 note=-",
                "NEXT 0" if c=="ack" else f"NEXT {i}" if i<length-1 else "BENCH_CANDIDATE neg=2900 pos=2900 sg_neg=5 sg_pos=7 pps=800 hold=1 score=20"])
        self.rows.append("READY")
    def write(self,b):self.sent.append(b)
    def readline(self,n):return (self.rows.pop(0)+"\n").encode()

class Link(unittest.TestCase):
    def test_ack(self):
        for length in (13,15,43,55):
            port=SerialStub(length,"")
            with redirect_stdout(io.StringIO()):
                result=cal105.series(port,io.StringIO(),io.StringIO(),length<16)
            self.assertEqual(result["sg_pos"],7)
            self.assertEqual(port.sent[3:],[f"ACK {i}\n".encode() for i in range(length-1)])
    def test_abort(self):
        for fault in ("dir","ack","timeout","cut"):
            port=SerialStub(13,fault)
            csv=io.StringIO()
            with redirect_stdout(io.StringIO()),self.assertRaises(ValueError):
                cal105.series(port,io.StringIO(),csv,True)
            self.assertEqual(len(port.sent),4)
            self.assertEqual(len(csv.getvalue().splitlines()),3)
