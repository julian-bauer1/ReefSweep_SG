"""Reconstruct expected distances from commanded pulses without serial I/O."""
import csv
from pathlib import Path
from collections import defaultdict

root = Path(__file__).resolve().parents[1] / 'measurements/v1.0.9-claude'
moves = defaultdict(list)
with (root/'test109_20261224_115638/samples.csv').open() as f:
    for row in csv.DictReader(f, delimiter=';'):
        moves[int(row['step'])].append(row)
assert list(moves) == list(range(1,62))
pos = None
offsets, free = [], defaultdict(list)
for rows in moves.values():
    r = rows[0]
    label, delta = r['label'], int(r['delta'])
    values = [(int(x['last']), int(x['sg'])) for x in rows if x['settled']=='1']
    if label == 'home_first':
        pos = 0
    elif label.startswith('home_') and label[5:].isdigit():
        first = next(p for p,sg in values if sg == 0)
        offsets.append(first-pos)
        print(label, 'expected', pos, 'first_zero', first, 'diff', first-pos)
        pos = 0
    elif pos is not None:
        pos += delta
        if label in ('warmup','free','random','center','end_center'):
            free[int(r['pps']), '+' if delta>0 else '-'].extend(sg for _,sg in values)
for key,v in sorted(free.items()):
    print(key, 'n',len(v),'min',min(v),'zeros',v.count(0))
assert offsets == [41,44,42,44,49] and pos == 1460
assert sum(map(len,free.values())) == 2775 and all(min(v)>0 for v in free.values())
