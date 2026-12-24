"""ReefSweep SGbench 1.0.11: centered dry bench, unloaded, no keyboard input.
Coordinates: pulses from the home stop (0) toward the other stop (travel)."""
import argparse, csv, datetime, pathlib, random, sys, time, zipfile

PPS = 1200
BACKOFF = 128
OVER = 150            # maximum search margin
SEARCH = 3072         # longest possible search (travel up to about 3000)
TOL = 40              # provisional plausibility window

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
    def __init__(self, link, rows, summary, side, ma):
        self.link, self.rows, self.summary = link, rows, summary
        self.side, self.ma = side, ma      # side: pulse sign toward the home stop
        self.pos = self.travel = self.sense = None
        self.step = 0

    def phase(self, lines):
        v = [int(x.split()[1]) for x in lines if x.startswith('MSCNT ')]
        if not v or not 0 <= v[-1] < 1024:
            raise RuntimeError('MSCNT not readable')
        return v[-1]
    def check(self):
        out = self.link.query('check')
        if not out or out[0] != 'CHECK OK':
            raise RuntimeError('driver check failed: ' + ' | '.join(out))
        return self.phase(out)
    def move(self, cmd, label, delta):
        """One move. delta in motor pulses. Returns (pulses sent, stopped by SG, settled samples)."""
        before = self.check()
        out = self.link.query(f'{cmd} {delta} {PPS} {self.ma}')
        return self.decode(cmd, label, delta, before, out)
    def decode(self, cmd, label, delta, before, out):
        end = out[-1].split() if out else []
        if len(end) != 3 or end[0] != 'END' or end[1] not in ('OK', 'STOP'):
            raise RuntimeError('move failed: ' + ' | '.join(out[-3:]))
        if not end[2].startswith("sent=") or not end[2][5:].isdigit():
            raise RuntimeError("invalid END frame")
        after = self.phase(out)
        sent, hit = int(end[2].split('=')[1]), end[1] == 'STOP'
        if not 0 < sent <= abs(delta) or (not hit and sent != abs(delta)) or (hit and cmd != 'seek'):
            raise RuntimeError('invalid pulse count or stop')
        if self.sense is None:
            moved = (after - before) % 1024
            for s in (1, -1):
                off = (moved - s * (sent if delta > 0 else -sent) * 16) % 1024
                if min(off, 1024 - off) <= 16:
                    self.sense = s
        self.step += 1
        samples = [tuple(map(int, x.split(';')[1:])) for x in out if x.startswith('S;')]
        for x in samples:
            self.rows.writerow([self.step, label, cmd, delta, sent, *x])
        data = [(last, sg) for first, last, sg, ok in samples if ok]
        if not data or any(not 0 <= first <= last <= sent or not 0 <= sg <= 1023
                           or ok not in (0,1) for first,last,sg,ok in samples):
            raise RuntimeError('invalid or missing settled data')
        if hit != (data[-1][1] == 0) or any(sg == 0 for _,sg in data[:-1]):
            raise RuntimeError('unexpected SG zero or inconsistent STOP')
        return sent, hit, data
    def backoff(self, label, sign):
        self.move('drive', label, -sign * BACKOFF)
    def first_home(self):
        self.move('drive', 'probe', self.side * 170)   # also learns the MSCNT direction
        if self.sense is None:
            raise RuntimeError('MSCNT direction unknown')
        self.pos = 1460 - 170
        self.home('first_home', tolerance=180)
    def goto(self, label, target):
        delta = target - self.pos
        if abs(delta) < 160:
            return []
        _, hit, data = self.move('seek', label, -self.side * delta)
        if hit:
            self.pos = None
            raise RuntimeError('unexpected stop on free move')
        self.pos = target
        return data
    def contact(self, label, sign, expected, tolerance, cap):
        self.pos = None
        sent, hit, _ = self.move('seek', label, sign * cap)
        diff = sent - expected
        result = 'MISSED' if not hit else 'EARLY' if diff < -tolerance else 'LATE' if diff > tolerance else 'OK'
        self.summary.writerow([label, 'seek', expected, sent, diff if hit else '', result])
        print(label, result, 'sent', sent, 'expected', expected)
        if result != 'OK':
            raise RuntimeError(label + ' ' + result + ' - position unknown')
        return sent

    def home(self, label, tolerance=TOL):
        expected = self.pos
        self.contact(label, self.side, expected, tolerance, min(3200, expected + max(OVER,tolerance+32)))
        self.backoff(label + '_backoff', self.side)
        self.pos = BACKOFF

    def measure(self):
        found = []
        for i in (1, 2):
            self.home(f'travel_home_{i}')
            sent = self.contact(f'travel_far_{i}', -self.side, 2920-BACKOFF, 150, SEARCH)
            found.append(BACKOFF + sent)
            if i == 2 and abs(found[0]-found[1]) > TOL:
                raise RuntimeError('inconsistent travel')
            self.backoff(f'travel_far_{i}_backoff', -self.side)
            self.pos = found[-1] - BACKOFF
        self.travel = min(found)
        print('Estimated travel in pulses:', found)
        self.summary.writerow(['travel','estimate',found[0],found[1],found[1]-found[0],'OK'])

def run(b, rng, a):
    b.first_home()
    for t in (1400, 200, 1400, 200, 1400, 200):
        b.goto('warmup', t)
    b.measure()
    for i in range(a.cycles):
        for j in range(4):
            options = [x for x in range(200,b.travel-199) if abs(x-b.pos)>=400]
            b.goto(f'free_{i+1}_{j+1}', rng.choice(options))
        b.home(f'noload_{i+1}')
    b.goto('end_center', b.travel // 2)

def find_port():
    from serial.tools import list_ports
    found = [p.device for p in list_ports.comports() if p.vid is not None]
    if len(found) != 1:
        sys.exit(f'USB ports found: {found}. Please pass --port COMx.')
    return found[0]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port')
    ap.add_argument('--home', type=int, choices=(-1, 1), default=-1)
    ap.add_argument('--ma', type=int, choices=(200, 250, 300), default=250)
    ap.add_argument('--cycles', type=int, default=5)
    ap.add_argument('--centered', action='store_true', required=True, help='dry 329 degree bench, cam centered')
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    if not 1 <= a.cycles <= 100:
        ap.error("cycles must be 1..100")
    import serial
    root = pathlib.Path('logs') / datetime.datetime.now().strftime('test111_%Y%m%d_%H%M%S')
    root.mkdir(parents=True)
    port = serial.Serial(None, 115200, timeout=.4, write_timeout=1)
    port.port = a.port or find_port()
    port.dtr = port.rts = False
    rc, b = 1, None
    with (root / 'serial.txt').open('w', encoding='utf8') as log, \
         (root / 'samples.csv').open('w', newline='') as f, \
         (root / 'summary.csv').open('w', newline='') as g:
        rows, summary = csv.writer(f, delimiter=';'), csv.writer(g, delimiter=';')
        rows.writerow('step label cmd delta sent first last sg settled'.split())
        summary.writerow('label note expected sent diff result'.split())
        try:
            port.open(); time.sleep(2); port.reset_input_buffer()
            link = Link(port, log)
            if not any('SGbench 1.0.11 |' in x for x in link.query('help')):
                raise RuntimeError('firmware 1.0.11 missing')
            b = Bench(link, rows, summary, a.home, a.ma)
            run(b, random.Random(a.seed), a)
            rc = 0
            print('\nDONE. Check the center mark visually.')
        except (Exception, KeyboardInterrupt) as e:
            try: port.write(b'!\n')
            except Exception: pass
            summary.writerow(['abort', '', '', '', '', repr(e)])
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
