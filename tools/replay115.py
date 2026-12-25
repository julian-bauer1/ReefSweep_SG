"""Offline replay of the archived 1.0.15 run. No serial port or hardware."""
import csv
from collections import Counter
from pathlib import Path
from statistics import mean, median, pstdev

root = Path(__file__).resolve().parents[1] / 'measurements/v1.0.15/test115_20261225_102351_996234'


def rows(name):
    with (root / name).open(newline='', encoding='utf8') as stream:
        yield from csv.DictReader(stream, delimiter=';')


def check(ok, where):
    if not ok:
        raise ValueError(f'Unexpected data at {where}')


def report(name, data):
    print(f'{name}: n={len(data)}, min={min(data)}, max={max(data)}, '
          f'mean={mean(data):.3f}, median={median(data)}, sd_pop={pstdev(data):.3f}')


def replay():
    legs = iter(rows('summary.csv'))
    samples = iter(rows('samples.csv'))
    serial = (root / 'serial.txt').read_text().splitlines()
    finishes = [line for line in serial if line.startswith('FINISH')]
    check(finishes == ['FINISH sweep OK 302 early=0 fault=none'] +
          ['FINISH init OK 2 early=0 fault=none'] * 30, 'shutdown')
    counts = Counter()

    def leg(block, step, name, delta, seek=False):
        row = next(legs)
        key = (block, str(step), name)
        check((row['block'], row['step'], row['label']) == key, key)
        check(row['result'] == 'OK' and row['stage'] == 'stage=OK' and
              row['fault'] == 'none' and int(row['early']) == 0, key)
        sent = int(row['sent'])
        check(int(row['delta']) == delta and int(row['hit']) == int(seek) and
              (0 < sent < abs(delta) if seek else sent == abs(delta)), key)
        valid = []
        for _ in range(int(row['count'])):
            s = next(samples)
            check((s['block'], s['step'], s['label']) == key and int(s['sent']) == sent, key)
            counts['samples'] += 1
            if s['settled'] == '1':
                valid.append(int(s['sg']))
        check(valid and valid.count(0) == int(seek) and (valid[-1] == 0) == seek, key)
        counts['legs'] += 1
        counts['contacts' if seek else 'free'] += 1
        if not seek:
            counts['free_samples'] += len(valid)
        return sent, int(row['width'])

    first, _ = leg('sweep', 1, 'home', -1640, True)
    check(1280 <= first <= 1620, 'home')
    widths, powered, starts = [], [], []
    for i in range(50):
        base, backoff = 2 + 6*i, 128 + 32*(i % 5)
        for offset, label, sign in [(0, 'right', 1), (2, 'left', -1)]:
            leg('sweep', base+offset, 'release', sign*backoff)
            sent, width = leg('sweep', base+offset+1, label, sign*(3120-backoff), True)
            check(width == sent+backoff and 2760 <= width <= 3096, base)
            widths.append(width)
        center = (sum(widths[-2:])+2)//4
        leg('sweep', base+4, 'center', center)
        sent, _ = leg('sweep', base+5, 'rehome', -(center+160), True)
        check(-96 <= sent-center <= 128, base)
        powered.append(sent-center)
    leg('sweep', 302, 'center', center)
    for i in range(1, 31):
        block = f'init{i}'
        sent, _ = leg(block, 1, 'home', -1640, True)
        check(1280 <= sent <= 1620, block)
        leg(block, 2, 'center', center)
        starts.append(sent-center)
    check(next(legs, None) is None and next(samples, None) is None, 'trailing rows')
    check(max(widths)-min(widths) <= 96 and counts['samples'] == 51795, 'run')
    print(dict(counts))
    for label, nums in [('right', widths[::2]), ('left', widths[1::2]), ('both', widths),
                        ('powered extra', powered), ('init extra', starts),
                        ('combined extra', powered+starts)]:
        report(label, nums)


if __name__ == '__main__':
    replay()
