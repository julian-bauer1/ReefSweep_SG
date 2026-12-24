"""Supervised SGbench transport. All motor decisions run on the ESP."""
import argparse, datetime, pathlib, re, time, json

def series(port, log, csv, blocks):
    def send(msg):
        log.write("> "+msg+"\n")
        port.write((msg+"\n").encode("ascii"))
    def read(timeout=2):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            raw=port.readline(256)
            if not raw: continue
            if not raw.endswith(b"\n"): raise ValueError("Incomplete serial frame")
            line=raw.decode("ascii").strip()
            if line:
                log.write(line+"\n")
                if not line[0].isdigit(): print(line,flush=True)
                return line
        raise ValueError("No reply")
    def query(cmd):
        send(cmd)
        lines=[]
        for _ in range(32):
            line=read()
            if line=="READY": return lines
            lines.append(line)
        raise ValueError("No READY")
    if not any("SGbench 1.0.7 |" in s for s in query("help")):
        raise ValueError("Expected 1.0.7")
    if "UART OK. Outputs disabled." not in query("check"):
        raise ValueError("Check failed")
    csv.write("run;phase;delta;pps;hold;t;stop;us;first;last;sg;settled\n")
    send(f"cycle {blocks}")
    centers=0
    for run in range(27+24*blocks):
        line=read(9)
        if not line.startswith(f"RUN {run} "):raise ValueError("Unexpected status")
        fields=dict(re.findall(r"(\w+)=([\w-]+)",line))
        d,v,h,t,sent,n,timeout,bad=[int(fields[k]) for k in
            ("delta","pps","hold","t","sent","n","timeout","bad")]
        if not 0<=n<=640:raise ValueError("Bad sample count")
        last=0
        clean=True
        for _ in range(n):
            row=read()
            idx,us,first,end,sg,settled=map(int,row.split(";"))
            csv.write(f"{idx};{fields['phase']};{d};{v};{h};{t};{fields['stop']};{us};{first};{end};{sg};{settled}\n")
            clean &= idx==run and last<=first<=end<=sent and 0<=sg<=510 and sg%2==0
            last=end
        status=read()
        if status.startswith("CUTOFF "):status=read()
        if not status.startswith("stage="):raise ValueError("Missing diagnostics")
        details=read()
        direction=details
        if details.startswith("start_IOIN="):details=read()
        csv.flush()
        log.flush()
        if details.startswith("FAIL"):raise ValueError(details)
        phase=fields['phase']
        fixed=phase in ('SWEEP','RELEASE','CENTER')
        guard=int(fields["guard"])
        cutoff=28 if guard and first>=guard and int(fields["active"]) else 2*t
        if not (clean and n and settled and 0<sent<=abs(d)<=3200 and
                1<=t<=24 and v==(1200 if run else 800) and h==int(run>0) and
                not timeout and not bad and status.startswith("stage=OK ") and
                status.endswith("GSTAT=0x00") and direction.endswith("start_DIR="+str(int(d>0))) and
                details.startswith("DATA ") and int(fields["fixed"])==int(fixed) and
                guard==(2800 if phase in ("TRAIN","VALID") and d<0 else 0)):
            raise ValueError("Inconsistent report")
        if fixed:
            if sent!=abs(d) or fields["stop"]!="PULSE_LIMIT":raise ValueError("Target missed")
        elif not (phase in ("INIT","TRAIN","VALID","TOUCH") and last==sent<abs(d)
                  and sg<=cutoff and fields["stop"]==("SG_ZERO" if sg==0 else "SG_LOW")):
            raise ValueError("Invalid contact")
        centers+=phase=="CENTER"
        result=read()
        if result.startswith("BENCH_DONE "):
            data={k:int(x) for k,x in re.findall(r"(\w+)=(\d+)",result)}
            if centers!=blocks+1 or phase!="CENTER" or data["blocks"]!=blocks or data["runs"]!=run+1 or read()!="READY":
                raise ValueError("Incomplete cycle")
            return data
        if result!=f"NEXT {run}":raise ValueError(result)
        send(f"ACK {run}")

def main():
    import serial
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",default="COM5")
    parser.add_argument("--blocks",type=int,required=True,choices=range(31))
    args=parser.parse_args()
    print("Nur trockener beaufsichtigter Prüfstand. Erste Richtung Minus.")
    print("Maximal",27+24*args.blocks,"Fahrten. Bei Knacken oder Druck sofort Versorgung trennen.")
    path=pathlib.Path("logs")/datetime.datetime.now().strftime("cal107_%Y%m%d_%H%M%S.txt")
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
            profile=series(port,log,csv,args.blocks)
            profile.update(firmware="1.0.7",blocks=args.blocks,current_ma=300,microsteps=16,
                           status="BENCH_DONE",pulses_per_turn=3200)
            with path.with_suffix(".json").open("x") as dest:json.dump(profile,dest,indent=2)
        except (KeyboardInterrupt,ValueError,OSError,KeyError) as exc:
            print("STOP",exc)
            log.write("STOP "+str(exc)+"\n")
            try: port.write(b"!\n")
            except OSError: pass
            return 1
        finally:
            port.close()
    return 0
if __name__=="__main__": raise SystemExit(main())
