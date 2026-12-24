"""Reproduce the 1.0.12 comparison from raw files, keeping failed sessions separate."""
import csv
from pathlib import Path
from statistics import mean

root=Path(__file__).resolve().parents[1]/'measurements'
def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f,delimiter=';'))

counts=0
diffs=[]
for folder in sorted((root/'v1.0.12').iterdir()):
    summary=rows(folder/'summary.csv')
    comp=rows(folder/'comparison.csv')
    if not comp:
        assert 'COM9' in summary[0]['result'] and not rows(folder/'samples.csv')
        print(folder.name,'COM9 not opened, excluded')
        continue
    samples=rows(folder/'samples.csv')
    free=[int(r['sg']) for r in samples if r['settled']=='1'
          and r['label'].startswith(('warmup','approach_'))]
    m=comp[0]['mode']
    final=[r for r in samples if r['label']=='final_'+m and r['settled']=='1']
    assert int(final[-1]['sg'])==0 and min(free)==32
    total=int(final[-1]['sent'])+(0 if m=='A' else 1200)
    assert total-1400==int(comp[0]['diff'])
    counts+=len(free)
    diffs.append(total-1400)
    print(folder.name,'n',len(free),'min',min(free),'delta',total-1400)
previous=[int(rows(p)[1]['diff']) for p in sorted((root/'v1.0.11').glob('*/summary.csv'))]
assert previous==[67,58] and diffs==[59,68,69] and counts==1839
print('free',counts,'1.0.11 + 1.0.12 mean',mean(previous+diffs))
