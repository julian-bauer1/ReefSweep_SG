import re,sys,subprocess,pathlib
p=pathlib.Path(sys.argv[1])
s=p.read_text()
blocks=s.split('\nRUN ')[1:]
seq=''
for i in [0,*range(15,21),*range(39,45)]:
    head=blocks[i].splitlines()[0]
    info=dict(re.findall(r'(\w+)=([\w-]+)',head))
    samples=re.findall(r'^\d+;\d+;(\d+);(\d+);(\d+);([01])$',blocks[i],re.M)
    assert len(samples)==int(info['n'])
    if i:assert info['pps']=='1200' and info['hold']=='1'
    seq+=f"{info['sent']} {len(samples)} {int(int(info['delta'])>0)} {1 if info['stop']=='SG_LOW' else 2}\n"
    seq+=''.join(' '.join(s)+'\n' for s in samples)
print("Reassembled quick test from 1.0.5 085007: INIT 0, TRAIN 15..20, VALID 39..44. No additional physical test.")
print(subprocess.check_output(['build/native/cal106','--read'],input=seq,text=True))
