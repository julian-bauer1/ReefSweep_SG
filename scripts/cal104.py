"""ReefSweep SGbench 1.0.4. Logging and heartbeat only, no angle configuration."""
import argparse, datetime, pathlib, re, time

def series(port, log, csv):
    def send(msg):
        log.write("> "+msg+"\n")
        port.write((msg+"\n").encode("ascii"))
    def read(timeout):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            raw=port.readline(256)
            if not raw: continue
            if not raw.endswith(b"\n"): raise ValueError("Incomplete serial frame")
            line=raw.decode("ascii").strip()
            if line:
                log.write(line+"\n")
                return line
        raise ValueError("No reply")
    def query(cmd):
        send(cmd)
        lines=[]
        for _ in range(32):
            line=read(2)
            if line=="READY": return lines
            lines.append(line)
        raise ValueError("No READY")
    if not any("SGbench 1.0.4 |" in s for s in query("help")):
        raise ValueError("Expected 1.0.4")
    if "UART OK. Outputs disabled." not in query("check"):
        raise ValueError("Check failed")
    csv.write("run;us;first;last;sg;settled\n")
    send("cal104")
    for run in range(13):
        status=read(9)
        print(status, flush=True)
        if status.startswith("FAIL"):
            if status.startswith("FAIL drive"): print(read(2))
            raise ValueError(status)
        match=re.fullmatch(r"RUN (\d+) delta=(-?\d+) threshold=(\d+) stop=SG_(?:ZERO|LOW) sent=(\d+) sg=(\d+) floor=(\d+) samples=(\d+) hold_cs=3",status)
        if not match: raise ValueError("Unexpected status")
        i,d,t,sent,event,floor,count=map(int,match.groups())
        if (i!=run or (d>0)!=bool(i%2) or not 1<=count<=640 or not 0<sent<abs(d)<=3200
            or not 1<=t<=8 or event>2*t): raise ValueError("Invalid run")
        last=0
        for _ in range(count):
            line=read(2)
            idx,us,first,end,sg,settled=map(int,line.split(";"))
            if idx!=run or not last<=first<=end<=sent or not 0<=sg<=510 or sg%2:
                raise ValueError("Sample error")
            last=end
            csv.write(line+"\n")
        if last!=sent or sg!=event or settled!=1: raise ValueError("Invalid event")
        result=read(2)
        log.flush()
        csv.flush()
        if run<12:
            if result!=f"NEXT {run}": raise ValueError(result)
            send(f"ACK {run}")
        else:
            if not result.startswith("BENCH_CANDIDATE ") or read(2)!="READY": raise ValueError(result)
            print(result)
            return result

def main():
    import serial
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",default="COM5")
    args=parser.parse_args()
    print("Nur trockener beaufsichtigter Prüfstand. 13 Fahrten, erste Richtung Minus.")
    print("Bei Knacken, Druck oder unerwartetem Verhalten sofort Motorversorgung trennen.")
    if input("Freigabe mit START: ").strip()!="START": return 2
    path=pathlib.Path("logs")/datetime.datetime.now().strftime("cal104_%Y%m%d_%H%M%S.txt")
    path.parent.mkdir(exist_ok=True)
    print(path)
    with path.open("x") as log,path.with_suffix(".csv").open("x") as csv:
        port=serial.Serial(None,115200,timeout=.4,write_timeout=.5)
        port.port=args.port
        port.dtr=port.rts=False
        port.open()
        try:
            time.sleep(2)
            port.reset_input_buffer()
            series(port,log,csv)
        except (KeyboardInterrupt,ValueError,OSError) as exc:
            print("STOP",exc)
            log.write("STOP "+str(exc)+"\n")
            try: port.write(b"!\n")
            except OSError: pass
            return 1
        finally:
            port.close()
    return 0
if __name__=="__main__": raise SystemExit(main())
