"""ReefSweep SGbench 1.0.9: hard-stop homing and SG recording, no user input."""
import argparse, csv, datetime, pathlib, random, statistics, sys, time, zipfile

HALF = 1460       # pulses from centre to each stop
TRAVEL = 2920     # stop to stop
EXTRA = 80        # push beyond the stop when the start position is unknown
OVER = 150        # push beyond the stop when the position is known
BACKOFF = 128     # more than one electrical period (64 pulses)
HOME_PPS = 1200
BASE = {800: 16, 1200: 30, 1600: 44, 3200: 100}  # lowest free SG in your 1.0.8 run

class Link:
    def __init__(self, port, log):
        self.p, self.log = port, log
    def read(self):
        end = time.monotonic() + 12
        while time.monotonic() < end:
            x = self.p.readline()
            if x:
                s = x.decode('ascii', 'replace').strip()
                self.log.write(s + '\n')
                if s:
                    return s
        raise RuntimeError('no answer from firmware')
    def query(self, cmd):
        self.log.write('> ' + cmd + '\n')
        self.p.write((cmd + '\n').encode())
        lines = []
        while len(lines) < 800:
            s = self.read()
            if s == 'READY':
                return lines
            lines.append(s)
        raise RuntimeError('too much output')

class Bench:
    def __init__(self, link, rows, side, ma):
        self.link, self.rows, self.side, self.ma = link, rows, side, ma
        self.pos = None   # pulses from centre, None = unknown
        self.step = 0
        self.phase = None  # driver MSCNT
        self.sense = None  # MSCNT direction relative to positive pulses
    def read_phase(self, lines):
        values = [int(x.split()[1]) for x in lines if x.startswith('MSCNT ')]
        if not values or values[-1] < 0:
            raise RuntimeError('MSCNT not readable')
        return values[-1]
    def drive(self, label, delta, pps):
        check = self.link.query('check')
        if not check or check[0] != 'CHECK OK':
            raise RuntimeError('driver check failed: ' + ' | '.join(check))
        before = self.read_phase(check)
        out = self.link.query(f'drive {delta} {pps} {self.ma}')
        if not out or not out[-1].startswith(f'END OK sent={abs(delta)}'):
            raise RuntimeError('move failed: ' + ' | '.join(out[-3:]))
        self.phase = self.read_phase(out)
        moved = (self.phase - before) % 1024
        if self.sense is None:
            # the first move may also snap the counter onto the 16 microstep
            # grid (up to 15 extra), so compare with a tolerance
            for sense in (1, -1):
                off = (moved - sense * delta * 16) % 1024
                if min(off, 1024 - off) <= 16:
                    self.sense = sense
            if self.sense is None:
                raise RuntimeError(f'unexpected MSCNT {before} -> {self.phase}')
        self.step += 1
        samples = [tuple(map(int, s.split(';')[1:])) for s in out if s.startswith('S;')]
        for s in samples:
            self.rows.writerow([self.step, label, delta, pps, self.ma, *s])
        return [(last, sg) for first, last, sg, settled in samples if settled]
    def home(self, label):
        s = self.side
        known = self.pos is not None
        dist = abs(s * HALF - self.pos) if known else None
        n = dist + OVER if known else TRAVEL + EXTRA
        # end every push in the same electrical phase, so the rotor always
        # settles at the same place against the stop
        if self.sense is None:
            # only before the very first push: short move toward the stop
            self.drive(label + '_probe', s * 170, HOME_PPS)
        now = self.read_phase(self.link.query('check'))
        n += (-(now // 16) * self.sense * s - n) % 64
        data = self.drive(label, s * n, HOME_PPS)
        self.drive(label + '_backoff', -s * BACKOFF, HOME_PPS)
        self.pos = s * (HALF - BACKOFF)
        if known:  # where the stop should have been reached, if nothing drifted
            free = [sg for p, sg in data if p < dist - 64]
            push = [sg for p, sg in data if p > dist + 64]
            if free and push:
                print(f'    SG free min/median {min(free)}/{statistics.median(free):.0f}'
                      f' | at stop {min(push)}/{statistics.median(push):.0f}')
    def goto(self, label, target, pps):
        delta = target - self.pos
        if abs(delta) < 160:
            return []
        data = self.drive(label, delta, pps)
        self.pos = target
        return data

def run(b, cycles, rng):
    print('1/4 homing against the stop (position unknown, may knock for up to 3 s)')
    b.home('home_first')
    b.goto('center', 0, HOME_PPS)
    print('2/4 warm-up at 3200 pps')
    for _ in range(3):
        for target in (640, 0, -640, 0):
            b.goto('warmup', target, 3200)
    print('3/4 free moves')
    for pps in (800, 1200, 1600, 3200):
        low = [sg for t in (640, 0, -640, 0) for _, sg in b.goto('free', t, pps)]
        if low:
            print(f'    {pps} pps: lowest SG {min(low)} (1.0.8: {BASE[pps]})')
    print(f'4/4 {cycles} cycles: random moves, then home again')
    for c in range(cycles):
        for _ in range(4):
            b.goto('random', rng.randint(-1100, 1100), HOME_PPS)
        b.home(f'home_{c + 1}')
    b.goto('end_center', 0, HOME_PPS)

def find_port():
    from serial.tools import list_ports
    found = [p.device for p in list_ports.comports() if p.vid is not None]
    if len(found) != 1:
        sys.exit(f'USB ports found: {found}. Please pass --port COMx.')
    return found[0]

def main():
    a = argparse.ArgumentParser()
    a.add_argument('--port')
    a.add_argument('--home', type=int, choices=(-1, 1), default=-1, help='side of the homing stop')
    a.add_argument('--ma', type=int, choices=(200, 250, 300), default=250)
    a.add_argument('--cycles', type=int, default=5)
    a.add_argument('--seed', type=int, default=1)
    args = a.parse_args()
    import serial
    root = pathlib.Path('logs') / datetime.datetime.now().strftime('test109_%Y%m%d_%H%M%S')
    root.mkdir(parents=True)
    port = serial.Serial(None, 115200, timeout=.4, write_timeout=1)
    port.port = args.port or find_port()
    port.dtr = port.rts = False
    rc = 1
    with (root / 'serial.txt').open('w', encoding='utf8') as log, \
         (root / 'samples.csv').open('w', newline='') as f:
        rows = csv.writer(f, delimiter=';')
        rows.writerow('step label delta pps ma first last sg settled'.split())
        try:
            port.open(); time.sleep(2); port.reset_input_buffer()
            link = Link(port, log)
            if not any('SGbench 1.0.9 |' in x for x in link.query('help')):
                raise RuntimeError('firmware 1.0.9 missing')
            run(Bench(link, rows, args.home, args.ma), args.cycles, random.Random(args.seed))
            print('DONE. All moves were executed. No sensor: position is NOT verified.')
            print('If homing works, the cam now sits at your centre mark.')
            rc = 0
        except (Exception, KeyboardInterrupt) as e:
            try: port.write(b'!\n')
            except Exception: pass
            print('STOP:', repr(e)); log.write('STOP ' + repr(e) + '\n')
        finally:
            port.close()
    with zipfile.ZipFile(root.with_suffix('.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for p in root.iterdir():
            z.write(p, p.name)
    print('Log:', root.with_suffix('.zip'))
    return rc

if __name__ == '__main__':
    sys.exit(main())
