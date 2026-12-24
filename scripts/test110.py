"""ReefSweep SGbench 1.0.10: travel measurement and long load test, no keyboard input.
Coordinates: pulses from the home stop (0) toward the other stop (travel)."""
import argparse, csv, datetime, pathlib, random, sys, time, zipfile

PPS = 1200
BACKOFF = 128
OVER = 150            # push beyond the expected stop
SEARCH = 3072         # longest possible search (travel up to about 3000)
TOL = 40              # farther from expected: false stop or lost steps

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
        self.stats = {}
    def phase(self, lines):
        v = [int(x.split()[1]) for x in lines if x.startswith('MSCNT ')]
        if not v or v[-1] < 0:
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
        end = out[-1].split() if out else []
        if len(end) != 3 or end[0] != 'END' or end[1] not in ('OK', 'STOP'):
            raise RuntimeError('move failed: ' + ' | '.join(out[-3:]))
        sent, hit = int(end[2].split('=')[1]), end[1] == 'STOP'
        if not hit and sent != abs(delta):
            raise RuntimeError('wrong pulse count')
        if self.sense is None:
            moved = (self.phase(out) - before) % 1024
            for s in (1, -1):
                off = (moved - s * (sent if delta > 0 else -sent) * 16) % 1024
                if min(off, 1024 - off) <= 16:
                    self.sense = s
        self.step += 1
        samples = [tuple(map(int, x.split(';')[1:])) for x in out if x.startswith('S;')]
        for x in samples:
            self.rows.writerow([self.step, label, cmd, delta, sent, *x])
        return sent, hit, [(last, sg) for first, last, sg, ok in samples if ok]
    def aligned(self, sign, n):
        """Lengthen a push so it ends in the same electrical phase every time."""
        now = self.check()
        return n + (-(now // 16) * self.sense * sign - n) % 64
    def backoff(self, label, sign):
        self.move('drive', label, -sign * BACKOFF)
    def first_home(self):
        self.move('drive', 'probe', self.side * 170)   # also learns the MSCNT direction
        if self.sense is None:
            raise RuntimeError('MSCNT direction unknown')
        self.move('drive', 'first_home', self.side * self.aligned(self.side, SEARCH))
        self.backoff('first_home', self.side)
        self.pos = BACKOFF
    def goto(self, label, target):
        delta = target - self.pos
        if abs(delta) < 160:
            return []
        _, _, data = self.move('drive', label, -self.side * delta)
        self.pos = target
        return data
    def home(self, label, note=''):
        """Stop at SG 0, otherwise run into the pulse limit. Returns the result."""
        expected = self.pos
        sent, hit, _ = self.move('seek', label, self.side * self.aligned(self.side, expected + OVER))
        diff = sent - expected if hit else ''
        result = 'MISSED' if not hit else 'EARLY' if diff < -TOL else 'LATE' if diff > TOL else 'OK'
        if result == 'EARLY':                           # recover without trusting SG
            self.move('drive', label + '_recover', self.side * self.aligned(self.side, expected - sent + OVER))
        self.backoff(label, self.side)
        self.pos = BACKOFF
        self.summary.writerow([label, note, expected, sent, diff, result])
        print(f'    {label}: {result}' + (f', {diff:+d} pulses' if hit else ''))
        s = self.stats.setdefault(label.rsplit('_', 1)[0], {'n': 0, 'OK': 0, 'MISSED': 0, 'EARLY': 0, 'LATE': 0, 'diff': []})
        s['n'] += 1; s[result] += 1
        if hit:
            s['diff'].append(diff)
        return result
    def measure(self):
        found = []
        for i in range(2):
            self.home(f'travel_home_{i + 1}')
            sent, hit, _ = self.move('seek', f'travel_far_{i + 1}', -self.side * SEARCH)
            if not hit:
                raise RuntimeError('far stop not detected, travel unknown')
            found.append(BACKOFF + sent)
            self.backoff('travel_far', -self.side)
            self.pos = found[-1] - BACKOFF
        print(f'    travel: {found[0]} and {found[1]} pulses ({found[1] * 360 / 3200:.1f} deg)')
        if abs(found[0] - found[1]) > TOL or min(found) < 800:
            raise RuntimeError('travel measurements do not agree')
        self.travel = min(found)

def countdown(text, seconds=5):
    print(f'\n\a>>> {text}')
    for i in range(seconds, 0, -1):
        print(f'    {i} ...', flush=True)
        time.sleep(1)

def free_moves(b, rng, label, count):
    low, zeros = 999, 0
    for _ in range(count):
        target = b.pos
        while abs(target - b.pos) < 400:
            target = rng.randint(200, b.travel - 200)   # never close to a stop
        for _, sg in b.goto(label, target):
            low, zeros = min(low, sg), zeros + (sg == 0)
    b.summary.writerow([label, 'free', '', '', '', f'min_sg={low} zeros={zeros}'])
    print(f'    {label}: lowest SG {low}, zeros {zeros}')

def run(b, rng, a):
    print('1) homing (may knock for up to 3 s) and warm-up')
    b.first_home()
    for t in (1400, 200, 1400, 200, 1400, 200):
        b.goto('warmup', t)
    print('2) measuring travel')
    b.measure()
    print(f'3) without load, {a.cycles} cycles')
    for i in range(a.cycles):
        free_moves(b, rng, f'noload_{i + 1}', 4)
        b.home(f'noload_{i + 1}')
    if not a.no_load:
        for name, how in (('light', 'LEICHT'), ('firm', 'KRAEFTIGER')):
            print(f'4) brake during free moves: {name}')
            for i in range(3):
                countdown(f'Gleich {how} mit dem Finger bremsen, nie zwischen Nocke und Anschlag')
                free_moves(b, rng, f'{name}_{i + 1}', 6)
                countdown('FINGER WEG, jetzt wird die Position geprueft')
                b.home(f'{name}_{i + 1}', 'check after braking, hands off')
        print('5) brake DURING the homing move')
        for i in range(3):
            b.goto('far', b.travel - 200)
            countdown('Gleich LEICHT bremsen, waehrend die Nocke zum Anschlag faehrt')
            b.home(f'brakehome_{i + 1}', 'finger on cam')
            countdown('FINGER WEG')
            b.goto('mid', b.travel // 2)
            b.home(f'after_{i + 1}', 'hands off')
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
    ap.add_argument('--cycles', type=int, default=30)
    ap.add_argument('--no-load', action='store_true', help='skip the finger phases')
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    import serial
    root = pathlib.Path('logs') / datetime.datetime.now().strftime('test110_%Y%m%d_%H%M%S')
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
            if not any('SGbench 1.0.10 |' in x for x in link.query('help')):
                raise RuntimeError('firmware 1.0.10 missing')
            b = Bench(link, rows, summary, a.home, a.ma)
            run(b, random.Random(a.seed), a)
            rc = 0
            print('\nDONE. The cam should now be in the middle.')
        except (Exception, KeyboardInterrupt) as e:
            try: port.write(b'!\n')
            except Exception: pass
            print('STOP:', repr(e)); log.write('STOP ' + repr(e) + '\n')
        finally:
            port.close()
    if b:
        groups = {}
        for name, s in b.stats.items():
            print(f"{name:12} {s['OK']}/{s['n']} ok, missed {s['MISSED']}, early {s['EARLY']}, late {s['LATE']}"
                  + (f", diff {min(s['diff']):+d}..{max(s['diff']):+d}" if s['diff'] else ''))
    with zipfile.ZipFile(root.with_suffix('.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for p in root.iterdir():
            z.write(p, p.name)
    print('Log:', root.with_suffix('.zip'))
    return rc

if __name__ == '__main__':
    sys.exit(main())
