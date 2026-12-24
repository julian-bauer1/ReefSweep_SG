import re,sys,subprocess,pathlib,collections
root=pathlib.Path(sys.argv[1])
stats=collections.Counter()
def replay(f,seq):
    print(f.name)
    print(subprocess.check_output(['build/native/cal105','--read'],input=seq,text=True))
for f in sorted(root.glob('sgbench_auto_*.txt')):
    seq=''
    for block in f.read_text(errors="replace").split("> probe ")[1:]:
        data=block.split('READY')[0]
        d,v,t=map(int,data.splitlines()[0].split())
        stop,n=re.search(r'stop=(\w+) completed=(\d+)',data).groups()
        stats[v,stop]+=1
        if not f.name.startswith('sgbench_auto_20261224'):continue
        samples=re.findall(r'^\d+;(\d+);(\d+);(\d+);(START|RUN)',data,re.M)
        seq+=f"{n} {len(samples)} {int(d>0)} {['PULSE_LIMIT','SG_LOW','SG_ZERO'].index(stop)}\n"
        for a,b,c,k in samples:seq+=f"{a} {b} {c} {int(k=='RUN')}\n"
    if seq:replay(f,seq)
print(sum(stats.values()),'legacy probe outcomes',stats)
for f in sorted(root.glob('cal104*.txt')):
    seq=''
    data=f.read_text()
    for block in data.split('\nRUN ')[1:]:
        head=block.splitlines()[0]
        samples=re.findall(r'^\d+;\d+;(\d+);(\d+);(\d+);([01])$',block,re.M)
        info=dict(re.findall(r'(\w+)=([\w-]+)',head))
        assert len(samples)==int(info['samples'])
        seq+=f"{info['sent']} {len(samples)} {int(int(info['delta'])>0)} {1 if info['stop']=='SG_LOW' else 2}\n"
        seq+=''.join(' '.join(s)+'\n' for s in samples)
    replay(f,seq)
    print("Legacy abort (no replay of missing samples):",data.splitlines()[-1])
