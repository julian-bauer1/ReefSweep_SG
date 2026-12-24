#!/usr/bin/env python3
"""Supervised dry-bench series; bounded recovery, absolute position is NOT measured."""
import argparse, csv, json, statistics
import datetime
import pathlib
import re
import sys
import time

STEPS_PER_DEG = 3200 / 360
THRESHOLD = {800: 5, 1200: 9, 1600: 15}
# Direction, mode, distance of release if same side, test velocity.
TRIALS = ((1, "initial", 0, 1600),
          (1, "return", 45, 1200), (1, "return", 60, 800),
          (-1, "cross", 0, 1600),
          (-1, "return", 45, 1200), (-1, "return", 60, 800),
          (1, "cross", 0, 1200),
          (1, "return", 30, 1600), (1, "return", 75, 800),
          (-1, "cross", 0, 1200),
          (-1, "return", 30, 1600), (-1, "return", 75, 800))


class StopSeries(Exception):
    pass


def pulses(degrees):
    return round(degrees * STEPS_PER_DEG)


def parse_move(lines):
    rows = [line for line in lines if line.startswith("stop=")]
    if len(rows) != 1:
        raise StopSeries("Missing or duplicate motion status")
    result = dict(re.findall(r"(\w+)=([\w-]+)", rows[0]))
    samples = []
    for line in lines:
        if re.fullmatch(r"\d+;\d+;\d+;\d+;(START|RUN)", line):
            us, first, last, sg, phase = line.split(";")
            samples.append((int(us), int(first), int(last), int(sg), phase))
    if not any(line.startswith("stage=OK ") for line in lines):
        raise StopSeries("Driver diagnostics not OK")
    try:
        sent, limit = int(result["completed"]), int(result["limit"])
        if not 0 <= sent <= limit:
            raise ValueError()
    except (ValueError, KeyError) as exc:
        raise StopSeries("Invalid motion count") from exc
    if any(not (0 <= first <= last <= sent) for _, first, last, _, _ in samples):
        raise StopSeries("Malformed sample pulse count")
    return result, samples, sent, limit


def validate_release(lines, count):
    result, samples, sent, limit = parse_move(lines)
    if result["stop"] != "PULSE_LIMIT" or sent != count or limit != count:
        raise StopSeries("Release motion did not finish normally")
    if result.get("next_seek") != "allowed-once":
        raise StopSeries("Release baseline inadequate")
    return sent


def validate_probe(lines, lo, hi, threshold):
    result, samples, sent, limit = parse_move(lines)
    if result["stop"] != "SG_LOW":
        raise StopSeries("Expected nonzero SG_LOW, received " + result["stop"])
    if limit != hi or not lo <= sent < hi:
        raise StopSeries(f"Stop outside expected window: {sent} / {lo}..{hi-1}")
    # Separate free-running samples from expected contact region.
    baseline = []
    next_first = 0
    for _, first, last, sg, phase in samples:
        if phase == "RUN" and last <= lo - pulses(5) and first >= next_first:
            baseline.append(sg)
            next_first = last + 16
    if len(baseline) < 3 or min(baseline) < 2 * threshold + 8:
        raise StopSeries("Free-running baseline insufficient before contact window")
    if not samples or samples[-1][4] != "RUN" or not 0 < samples[-1][3] <= 2 * threshold:
        raise StopSeries("Missing final threshold crossing")
    return sent, min(baseline), samples[-1][3]


def run_series(command, emit, span, start, tolerance, direction=1, cross_tolerance=12, profile="mixed"):
    previous = None
    for n, (sign, mode, backoff, speed) in enumerate(TRIALS, 1):
        sign *= direction
        if profile == "reference":
            speed = 1600
            # 40deg instead of 30: allow enough settled baseline samples
            # before the expected contact window at the reference speed.
            if mode == "return":
                backoff = max(backoff, 40)
        emit(f"\nTRIAL {n}/{len(TRIALS)} direction={sign:+d} mode={mode} pps={speed}")
        if mode == "initial":
            expected, tol = start, 15
        elif mode == "cross":
            if previous != -sign:
                raise StopSeries("Internal direction mismatch")
            expected, tol = span, cross_tolerance
        else:
            if previous != sign:
                raise StopSeries("Internal direction mismatch")
            command("check", require_ok=True)
            count = pulses(backoff)
            validate_release(command(f"free {-sign * count} 1600 15"), count)
            expected, tol = count / STEPS_PER_DEG, tolerance
        lo, hi = pulses(expected - tol), pulses(expected + tol)
        if not 0 < lo < hi <= 3200:
            raise StopSeries("Invalid motion window")
        threshold = THRESHOLD[speed]
        emit(f"EXPECT {expected:.2f}deg; window={lo}..{hi-1} pulses; SGTHRS={threshold}")
        command("check", require_ok=True)
        sent, base, sg = validate_probe(command(f"probe {sign * hi} {speed} {threshold}"),
                                        lo, hi, threshold)
        emit(f"CANDIDATE {n}: direction={sign:+d} speed={speed} angle={sent/STEPS_PER_DEG:.2f} "
             f"baseline_min={base} contact_sg={sg} error_deg={sent/STEPS_PER_DEG-expected:+.2f}")
        previous = sign
    emit("SERIES COMPLETE: 12/12 threshold candidates. Physical contact must be visually verified.")


def baseline_values(samples, lo):
    values = []
    next_first = 0
    for _, first, last, sg, phase in samples:
        if phase == "RUN" and last <= lo - pulses(5) and first >= next_first:
            values.append(sg)
            next_first = last + 16
    return values


def evaluate_trial(lines, lo, hi, threshold):
    """Distinguish measurements that failed from a loss of control."""
    result, samples, sent, limit = parse_move(lines)
    reason = result.get("stop")
    if limit != hi or not samples:
        raise StopSeries("Missing samples or unexpected pulse budget")
    if reason not in ("PULSE_LIMIT", "SG_LOW", "SG_ZERO"):
        raise StopSeries("Hard motion fault: " + str(reason))
    if reason == "PULSE_LIMIT" and sent != hi:
        raise StopSeries("Incomplete pulse-limit move")
    if reason in ("SG_LOW", "SG_ZERO"):
        if samples[-1][4] != "RUN" or samples[-1][2] > sent:
            raise StopSeries("Inconsistent stall sample")
        sg = samples[-1][3]
        if (reason == "SG_ZERO" and sg != 0) or (reason == "SG_LOW" and not 0 < sg <= 2 * threshold):
            raise StopSeries("Inconsistent stall value")
    if any(sg > 510 or sg & 1 for _, _, _, sg, _ in samples):
        raise StopSeries("Invalid SG sample")
    base = baseline_values(samples, lo)
    window = [sg for _, first, _, sg, phase in samples if phase == "RUN" and first >= lo]
    free_min = min(base) if len(base) >= 3 else None
    window_min = min(window) if window else None
    if reason == "PULSE_LIMIT":
        outcome = "MISS"
    elif sent < lo:
        outcome = "EARLY"
    elif sent >= hi:
        outcome = "LATE"
    elif reason == "SG_ZERO":
        outcome = "ZERO"
    elif free_min is None or free_min < 2 * threshold + 8:
        outcome = "LOW_MARGIN"
    else:
        outcome = "CANDIDATE"
    return dict(outcome=outcome, reason=reason, sent=sent, free_min=free_min,
                window_min=window_min, final_sg=samples[-1][3])


def learned_threshold(results, speed, threshold):
    """Only raise after repeated misses with an observed separate late dip.
    No increase based on contact assumptions, no current/ramp changes.
    """
    if speed == 1600 or any(r["outcome"] not in ("MISS", "CANDIDATE") for r in results):
        return None
    misses = [r for r in results if r["outcome"] == "MISS"]
    if len(misses) < 2 or any(r["free_min"] is None for r in results):
        return None
    if any(r["window_min"] is None for r in misses):
        return None
    free_floor = min(r["free_min"] for r in results)
    late_worst = max(r["window_min"] for r in misses)
    if late_worst <= 2*threshold or free_floor - late_worst < 8:
        return None
    proposed = (late_worst + 1)//2
    ceiling = min((free_floor-8)//2, THRESHOLD[speed]+3)
    return proposed if threshold < proposed <= ceiling else None


def run_adaptive(command, emit, span, start, tolerance, direction=1,
                 cross_tolerance=12, repeats=3, speeds=(1600,1200,800), confirm_zero=None, test_overrun=None):
    """Repeat each setting, with bounded reverse-only recovery from soft results."""
    if span < 180 or repeats not in (3, 4, 5):
        raise StopSeries("Adaptive series requires span >=180deg and 3..5 repetitions")
    if test_overrun is not None and (speeds != (800,) or not tolerance <= test_overrun <= 10):
        raise StopSeries("Extended travel only at 800pps, max +10 degrees")
    totals = []
    recovery_count = 0
    max_recoveries = 2 * 3 * repeats + 2 * 2 * repeats

    def summary():
        emit("\nSUMMARY (SG candidates; physical contact not measured)")
        for sign, speed, threshold, rows in totals:
            counts = {k:sum(r["outcome"] == k for r in rows)
                      for k in ("CANDIDATE","MISS","EARLY","ZERO","LOW_MARGIN","LATE")}
            emit(f"BLOCK dir={sign:+d} pps={speed} SGTHRS={threshold} n={len(rows)} "
                 + " ".join(f"{k}={v}" for k,v in counts.items()))
        emit(f"Recovery attempts={recovery_count}/{max_recoveries}")

    def release(sign, degrees):
        count = pulses(degrees)
        if not 0 < count <= 800:
            raise StopSeries("Invalid release path")
        command("check", require_ok=True)
        validate_release(command(f"free {-sign * count} 1600 15"), count)
        return count / STEPS_PER_DEG

    def approach(sign, expected, tol, speed, threshold, upper_tol=None):
        lo, hi = pulses(expected-tol), pulses(expected+(tol if upper_tol is None else upper_tol))
        if not 0 < lo < hi <= 3200:
            raise StopSeries("Invalid contact window")
        emit(f"EXPECT {expected:.2f}deg; window={lo}..{hi-1}; pps={speed} SGTHRS={threshold}")
        command("check", require_ok=True)
        lines = command(f"probe {sign * hi} {speed} {threshold}")
        result = evaluate_trial(lines,lo,hi,threshold)
        emit("RESULT " + " ".join(f"{k}={v}" for k,v in result.items()))
        return result

    def reference(sign, expected, tol, label):
        emit(f"REFERENCE {label} direction={sign:+d}")
        r = approach(sign,expected,tol,1600,15)
        if r["outcome"] == "CANDIDATE":
            return r
        # A CRC-valid zero in RUN may mean a real stall, but requires a
        # human observation before using it as a positioning reference.
        if (r["outcome"] == "ZERO" and confirm_zero is not None
                and r["free_min"] is not None and r["free_min"] >= 38
                and pulses(expected-tol) <= r["sent"] < pulses(expected+tol)):
            emit("REFERENCE ZERO: motor disabled; only confirm if physical contact was visibly reached.")
            if confirm_zero():
                emit("REFERENCE ZERO visually confirmed; continuing, not counted as SG_LOW.")
                return r
        raise StopSeries("Reference not established: " + r["outcome"])

    def recover(sign, expected, r):
        nonlocal recovery_count
        if recovery_count >= max_recoveries:
            raise StopSeries("Recovery budget exhausted")
        # Previous reference + 45..75deg release establish a local test sector.
        # Move away even after a miss; never retry directly into the hard stop.
        # Early stop may leave a gap; estimate from the *commanded* pulse count.
        # No encoder: if the new reference cannot be found, terminate.
        residual = max(0.0, expected - r["sent"]/STEPS_PER_DEG)
        if residual > 75 or expected > 75.1:
            raise StopSeries("Recovery location uncertain")
        recovery_count += 1
        emit(f"RECOVERY {recovery_count}: {r['outcome']}; reverse 45deg, "
             f"estimated residual={residual:.2f}deg")
        retreat = release(sign,45)
        reference(sign,retreat+residual,10,"reacquire")

    def block(sign, speed, threshold):
        rows = []
        totals.append((sign,speed,threshold,rows))
        offsets = (45,60,75,45,60)
        emit(f"\nSETTING dir={sign:+d} pps={speed} SGTHRS={threshold} repeats={repeats}")
        for i in range(repeats):
            emit(f"TRIAL {i+1}/{repeats} offset={offsets[i]}deg")
            expected = release(sign,offsets[i])
            r = approach(sign,expected,tolerance,speed,threshold,upper_tol=test_overrun)
            rows.append(r)
            if r["outcome"] != "CANDIDATE":
                recover(sign,expected,r)
        return rows

    try:
        reference(direction,start,15,"initial")
        for idx,sign in enumerate((direction,-direction)):
            if idx:
                reference(sign,span,cross_tolerance,"opposite side")
            for speed in speeds:
                threshold = THRESHOLD[speed]
                rows = block(sign,speed,threshold)
                new = learned_threshold(rows,speed,threshold)
                if new is not None:
                    emit(f"LEARN dir={sign:+d} pps={speed}: SGTHRS {threshold}->{new}; "
                         "repeat complete setting; no current change")
                    block(sign,speed,new)
                elif any(r["outcome"] != "CANDIDATE" for r in rows):
                    emit("LEARN no supported threshold adjustment; retain failure data")
        emit("SERIES COMPLETE: all scheduled blocks attempted; see SUMMARY.")
    finally:
        summary()


def require(condition, reason):
    if not condition:
        raise StopSeries(reason)


def assess(lines, sign, speed, threshold, lo, hi, legacy=False):
    result, samples, sent, limit = parse_move(lines)
    def field(name):
        values = re.findall(r"\b" + name + r"=(-?\d+)\b", "\n".join(lines))
        require(len(values)==1, "Missing/duplicate "+name)
        return int(values[0])

    require(result.get("stop") in ("SG_LOW","SG_ZERO"), "No SG event: "+str(result))
    require(limit==hi and lo<=sent<hi, f"Unexpected travel: {sent} outside [{lo},{hi})")
    require(field("start_DIR")==int(sign>0) and field("current_ma")==300
            and field("ramp")==200 and field("confirm")==1 and field("threshold")==threshold
            and field("extra_after_decision")==0 and field("decision_step")==sent
            and any(s.endswith("GSTAT=0x00") for s in lines if s.startswith("stage=OK ")),
            "Direction, reset, settings or timing inconsistent")
    if not legacy:
        require(field("motion_delta")==sign*hi and field("pps")==speed
                and field("samples")==len(samples), "Motion echo or sample count mismatch")
    gate=field("gate")
    require(gate==16*((speed-400)//200+1), "Wrong acceleration gate")
    prev=clock=0
    free=[]
    independent=[]
    next_step=gate
    for us,first,last,sg,phase in samples:
        require(clock<us and prev<=first<=last and sg<=510 and sg%2==0
                and (phase=="RUN")== (first>=gate), "Invalid telemetry")
        prev,clock=last,us
        if phase=="RUN" and last<=lo-pulses(5):
            free.append(sg)
            if first>=next_step:
                independent.append(sg)
                next_step=last+16
    require(len(independent)>=8 and samples[-1][4]=="RUN" and prev==sent,"Incomplete profile")
    end=samples[-1][3]
    require(end<=2*threshold and (end==0)==(result["stop"]=="SG_ZERO"),
            "Missing terminal event")
    require(all(s[3]>2*threshold for s in samples[:-1] if s[4]=="RUN"),"Earlier low sample")
    ordered=sorted(independent)
    return dict(steps=sent, deg=round(sent/STEPS_PER_DEG,2), minimum=min(free),
                p05=ordered[len(ordered)//20], median=statistics.median(ordered),
                p95=ordered[19*len(ordered)//20], maximum=max(free), event=end,
                drop=statistics.median(ordered)-end, n=len(ordered))


def learn(rows):
    floor=min(r["minimum"] for r in rows)
    event=max(r["event"] for r in rows)
    # First crossing is censored by the acquisition threshold.
    # Choose the even midpoint, then validate on fresh passes.
    return dict(sgthrs=(floor+event)//4, gap=floor-event, floor=floor, event_max=event)


def check_travel(runs):
    centers={}
    for d, group in runs.items():
        angles=[r["deg"] for r in group]
        if not angles:
            continue
        require(max(angles)-min(angles)<=6,
                f"DIR {d:+d}: travel scatter above 6 deg: {angles}")
        centers[d]=statistics.median(angles)
    if len(centers)==2:
        require(abs(centers[1]-centers[-1])<=8,
                f"Direction medians differ by more than 8 deg: {centers}")
    return centers


def calibrate(command, emit, args, path):
    sign=1 if args.direction=="+" else -1
    speeds=[args.speed] if args.speed else [800,1200,1600]
    span=args.span_deg
    tol=args.cross_tolerance_deg
    history=[]
    candidates=[]
    with path.with_suffix(".samples.csv").open("x",newline="") as fp:
        out=csv.writer(fp,delimiter=";")
        out.writerow("run phase dir pps sgthrs stop us first last sg state".split())
        def drive(phase, speed, t, distance, margin):
            nonlocal sign
            lo,hi=pulses(distance-margin),pulses(distance+margin)
            emit(f"{phase} DIR={sign:+d} pps={speed} SGTHRS={t}")
            command("check",require_ok=True)
            lines=command(f"probe {sign*hi} {speed} {t}")
            res,data,_,_=parse_move(lines)
            for s in data:
                out.writerow([len(history)+1,phase,sign,speed,t,res.get("stop"),*s])
            fp.flush()
            r=assess(lines,sign,speed,t,lo,hi)
            r.update(direction=sign,pps=speed,phase=phase,threshold=t)
            emit("MEASURE "+json.dumps(r))
            sign=-sign
            history.append(r)
            return r

        drive("INIT",1600,15,args.start_deg,15)
        for speed in speeds:
            runs={1:[],-1:[]}
            for _ in range(2*args.repeats):
                group=runs[sign]
                group.append(drive("TRAIN",speed,THRESHOLD[speed],span,tol))
                centers=check_travel(runs)
            fit={d:dict(learn(group),center_deg=centers[d]) for d,group in runs.items()}
            emit("FIT "+json.dumps(fit))
            all_deg=[r["deg"] for group in runs.values() for r in group]

            if min(v["gap"] for v in fit.values())<8:
                emit("No separation at this speed")
                continue
            candidates.append(dict(pps=speed,fit=fit,span=statistics.median(all_deg),
                                   reserve=min(v["gap"] for v in fit.values())))
        require(candidates,"No usable SG separation")
        best=max(candidates,key=lambda x:x["reserve"])
        validation={1:[],-1:[]}
        for _ in range(6):
            model=best["fit"][sign]
            t=model["sgthrs"]
            r=drive("VALIDATE",best["pps"],t,span,tol)
            validation[r["direction"]].append(r)
            check_travel(validation)
            require(abs(r["deg"]-model["center_deg"])<=4 and r["minimum"]>=2*t+4,
                    "Validation failed: position or SG margin")
        report=dict(status="BENCH_CANDIDATE",current_ma=300,ramp=200,selected=best,
                    candidates=candidates,runs=history)
        with path.with_suffix(".candidate.json").open("x") as dest:
            json.dump(report,dest,indent=2)
        emit("BENCH_CANDIDATE "+json.dumps(best))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True)
    parser.add_argument("--span-deg", type=float, required=True,
                        help="Measured free angle from one physical contact side to the other")
    parser.add_argument("--start-deg", type=float, default=180,
                        help="Approximate distance to first stop, +/-15deg allowed")
    parser.add_argument("--tolerance-deg", type=float, default=5, choices=[3, 5],
                        help="Tolerance for subsequent contact windows (default 5 degrees)")
    parser.add_argument("--cross-tolerance-deg", type=float, default=12, choices=[5, 8, 12],
                        help="Tolerance for travel between opposite stop sides")
    parser.add_argument("--direction", choices=["+", "-"], default="+")
    parser.add_argument("--profile", choices=["calibrate","mixed", "reference", "adaptive", "focus"], default="focus",
                        help="focus: 800pps test blocks; adaptive: all speeds; reference: 1600pps only")
    parser.add_argument("--overrun-deg", type=float, choices=[5,10], default=10,
                        help="focus only: upper travel margin for 800pps tests; default +10 degrees")
    parser.add_argument("--repeats", type=int, choices=[3,4,5], default=3)
    parser.add_argument("--log", type=pathlib.Path)
    parser.add_argument("--speed",type=int,choices=[800,1200,1600])
    args = parser.parse_args()
    if args.profile=="calibrate" and (not 330<=args.span_deg<=350 or not 150<=args.start_deg<=190):
        parser.error("Calibration requires near-center start and 330..350 deg travel")
    if not 90 <= args.span_deg <= 360 - args.cross_tolerance_deg or not 25 <= args.start_deg <= args.span_deg - 15 or args.start_deg+15>360:
        parser.error("span 90..(360-tolerance), start 25..(span-15) degrees required")
    if args.start_deg < 45:
        parser.error("initial approach needs at least 45 degrees of clear travel")
    if args.profile in ("adaptive","focus") and args.span_deg < 180:
        parser.error("Adaptive series requires span >=180 degrees")
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = args.log or pathlib.Path("logs") / f"sgbench_auto_{stamp}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    print("DRY, supervised bench only. No pump, no hands near cam. Independent power cutoff accessible.")
    print("First move towards contact in selected DIR. Verify measured distances and direction before arming.")
    print(f"Span={args.span_deg}deg; first approach={args.start_deg}deg; direction={args.direction}; profile={args.profile}; repeats={args.repeats}; log={path}")
    if input("Type START to authorize the entire bounded test series: ").strip() != "START":
        return 2
    import serial
    port = serial.Serial(port=None, baudrate=115200, timeout=0.15, write_timeout=1)
    port.port = args.port
    port.dtr = False
    port.rts = False
    with path.open("x", encoding="utf-8", buffering=1) as log:
        def emit(s):
            print(s, flush=True)
            print(s, file=log, flush=True)

        def command(cmd, require_ok=False):
            emit("> " + cmd)
            port.write((cmd + "\n").encode("ascii"))
            port.flush()
            lines = []
            deadline = time.monotonic() + 16
            pending = b""
            while time.monotonic() < deadline:
                pending += port.read(1)
                if len(pending) > 1024:
                    raise StopSeries("Serial frame too long")
                if not pending.endswith(b"\n"):
                    continue
                try:
                    line = pending.decode("utf-8", errors="strict").strip()
                except UnicodeError as exc:
                    raise StopSeries("Invalid serial frame") from exc
                pending = b""
                if not line:
                    continue
                emit(line)
                if line == "READY":
                    if require_ok and "UART OK. Outputs disabled." not in lines:
                        raise StopSeries("UART check failed")
                    if any("Buffered input discarded" in s or "Invalid command" in s for s in lines):
                        raise StopSeries("Unexpected command response")
                    return lines
                if "SGbench" in line and cmd != "help":
                    raise StopSeries("Unexpected firmware restart")
                lines.append(line)
            raise StopSeries("No READY within timeout; no more motion commands")

        try:
            emit(f"SGbench auto 1.0.4-R2 / firmware 1.0.4 expected {datetime.datetime.now().isoformat()} args={vars(args)}")
            port.open()
            time.sleep(2)
            port.reset_input_buffer()
            # Read-only handshake, no motion if wrong firmware.
            reply = command("help")
            if not any("SGbench 1.0.4" in s for s in reply) or not any("probe <signed_steps>" in s for s in reply):
                raise StopSeries("Wrong firmware; flash 1.0.4 audit build")
            for cmd in ("current 300", "ramp 200", "confirm 1"):
                if "Setting changed. Repeat check." not in command(cmd):
                    raise StopSeries("Setting rejected")
            direction = 1 if args.direction == "+" else -1
            if args.profile=="calibrate":
                calibrate(command,emit,args,path)
            elif args.profile in ("adaptive","focus"):
                def confirm_zero():
                    return input("Physical contact visibly reached? Type CONTACT to continue, anything else to abort: ").strip() == "CONTACT"
                run_adaptive(command, emit, args.span_deg, args.start_deg, args.tolerance_deg,
                             direction, args.cross_tolerance_deg, args.repeats,
                             speeds=(800,) if args.profile=="focus" else (1600,1200,800),
                             confirm_zero=confirm_zero if args.profile=="focus" else None,
                             test_overrun=args.overrun_deg if args.profile=="focus" else None)
            else:
                run_series(command, emit, args.span_deg, args.start_deg, args.tolerance_deg,
                           direction, args.cross_tolerance_deg, args.profile)
            return 0
        except (KeyboardInterrupt, StopSeries, OSError, serial.SerialException) as exc:
            emit(f"SERIES ABORTED: {type(exc).__name__}: {exc}")
            if port.is_open:
                try:
                    port.write(b"!\n")
                    port.flush()
                except (OSError, serial.SerialException):
                    pass
            emit("No further automatic motion. Switch power off, verify cam position before restarting.")
            return 1
        finally:
            if port.is_open:
                port.close()
            emit(f"Log: {path}")


if __name__ == "__main__":
    sys.exit(main())
