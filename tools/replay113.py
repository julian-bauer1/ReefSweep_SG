"""Recompute 1.0.13 values from logged STEP counts. Mechanical position is unknown."""
import csv
from pathlib import Path
from statistics import mean

root=Path(__file__).resolve().parents[1]/'measurements/v1.0.13/test113_20261224_152327_127975'
def read(name):
    with (root/name).open(newline='') as f:
        return list(csv.DictReader(f,delimiter=';'))

cases=read('comparison.csv')
assert len(cases)==10
samples=read('samples.csv')
assert {(c['mode'],int(c['backoff'])) for c in cases}=={(m,n) for m in 'BC' for n in range(128,257,32)}
free=[int(s['sg']) for s in samples if s['settled']=='1'
      and not s['label'].endswith(('approach','return','home'))]
zeros=[s for s in samples if s['settled']=='1' and s['sg']=='0']
assert len(free)==1914 and min(free)==32 and len(zeros)==21
for c in cases:
    assert int(c['approach'])-1400==int(c['approach_diff'])
    assert int(c['returned'])-int(c['backoff'])==int(c['diff'])
    assert c['mscnt_release']==c['mscnt_before_return']
    assert c['result']=='LATE'
for group in ('B','C','BC'):
    selected=[r for r in cases if r['mode'] in group]
    print(group,'approach',mean(int(r['approach_diff']) for r in selected),
          'return',mean(int(r['diff']) for r in selected))
print('free windows',len(free),'minimum',min(free),'SG zero windows',len(zeros))
