"""Offline catalog and replay. No serial access. Python 3.9+."""
from pathlib import Path
import hashlib,csv,io,sys,json,statistics,re
root=Path(__file__).resolve().parents[1]
base=root/'measurements'
def catalog():
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['version','session','filename','bytes','sha256'])
    for p in sorted(base.glob('v*/*/*')):
        if p.is_file():
            d=p.read_bytes()
            w.writerow([*p.relative_to(base).parts,len(d),hashlib.sha256(d).hexdigest()])
    return out.getvalue()
def replay():
    result={}
    for v in ['v1.0.7','v1.0.8','v1.0.9']:
        values=[]
        for path in sorted((base/v).glob('*/*.txt')):
            text=path.read_text(encoding='utf8',errors='replace')
            prev=None
            for line in text.splitlines():
                if not line.startswith('RUN '):continue
                row=dict(re.findall(r'(\w+)=([\w-]+)',line))
                if prev and abs(int(prev['delta']))==533 and int(prev['sent'])==533 and prev['stop']=='PULSE_LIMIT' and int(row['delta'])*int(prev['delta'])<0 and abs(int(row['delta']))==613 and row['stop'] in ['SG_LOW','SG_ZERO']:
                    values.append(dict(session=path.parent.name,run=int(line.split()[1]),pps=int(row['pps']),direction='+' if int(row['delta'])>0 else '-',extra=int(row['sent'])-533))
                prev=row
        extra=[r['extra'] for r in values]
        result[v]={'count':len(values),'mean':statistics.mean(extra) if extra else None,'rows':values}
    return result
if __name__=='__main__':
    manifest=base/'index.csv'
    if '--update' in sys.argv:manifest.write_bytes(catalog().encode())
    if manifest.read_text()!=catalog():raise SystemExit('Manifest mismatch: check data before --update')
    print(json.dumps(replay(),indent=2))
