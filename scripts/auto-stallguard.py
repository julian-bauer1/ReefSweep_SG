#!/usr/bin/env python3
"""Supervised dry-bench series; no retries, absolute position is NOT measured."""
import argparse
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


def run_series(command, emit, span, start, tolerance, direction=1, cross_tolerance=12):
    previous = None
    for n, (sign, mode, backoff, speed) in enumerate(TRIALS, 1):
        sign *= direction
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
    parser.add_argument("--log", type=pathlib.Path)
    args = parser.parse_args()
    if not 90 <= args.span_deg <= 360 - args.cross_tolerance_deg or not 25 <= args.start_deg <= args.span_deg - 15 or args.start_deg+15>360:
        parser.error("span 90..(360-tolerance), start 25..(span-15) degrees required")
    if args.start_deg < 45:
        parser.error("initial approach needs at least 45 degrees of clear travel")
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = args.log or pathlib.Path("logs") / f"sgbench_auto_{stamp}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    print("DRY, supervised bench only. No pump, no hands near cam. Independent power cutoff accessible.")
    print("First move towards contact in selected DIR. Verify measured distances and direction before arming.")
    print(f"Span={args.span_deg}deg; first approach={args.start_deg}deg; direction={args.direction}; log={path}")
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
            emit(f"SGbench auto 1.0.1 {datetime.datetime.now().isoformat()} args={vars(args)}")
            port.open()
            time.sleep(2)
            port.reset_input_buffer()
            # Read-only handshake, no motion if wrong firmware.
            reply = command("help")
            if not any("SGbench 1.0.1" in s for s in reply) or not any("probe <signed_steps>" in s for s in reply):
                raise StopSeries("Wrong firmware; flash 1.0.1 auto-enabled build")
            for cmd in ("current 300", "ramp 200", "confirm 1"):
                if "Setting changed. Repeat check." not in command(cmd):
                    raise StopSeries("Setting rejected")
            run_series(command, emit, args.span_deg, args.start_deg, args.tolerance_deg,
                       1 if args.direction == "+" else -1, args.cross_tolerance_deg)
            return 0
        except (KeyboardInterrupt, StopSeries, OSError, serial.SerialException) as exc:
            emit(f"SERIES ABORTED: {type(exc).__name__}: {exc}")
            if port.is_open:
                try:
                    port.write(b"!\n")
                    port.flush()
                except (OSError, serial.SerialException):
                    pass
            emit("No automatic retries. Switch power off, verify cam position before restarting.")
            return 1
        finally:
            if port.is_open:
                port.close()
            emit(f"Log: {path}")


if __name__ == "__main__":
    sys.exit(main())
