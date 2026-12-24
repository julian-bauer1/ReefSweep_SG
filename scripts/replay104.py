import re,sys,subprocess,pathlib,collections
files=sorted(pathlib.Path(sys.argv[1]).glob('sgbench_auto_*.txt'))
stats=collections.Counter()
for f in files:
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
    if seq:
        print(f.name,"sent floor event decision (first approach at 1600, legacy acquisition)")
        print(subprocess.check_output(['build/native/cal104','--read'],input=seq,text=True))
print(len(files),'logs',sum(stats.values()),'probes',stats)
