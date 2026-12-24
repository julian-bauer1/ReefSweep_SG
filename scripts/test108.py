"""ReefSweep 1.0.8. Supervised comparison, no persistent reference."""
import argparse,csv,datetime,pathlib,re,sys,time,zipfile

SOFT={'EARLY','LATE','MISSED','FREE_LOAD','RELEASE_LOAD'}
def plan():
    for phase in 'ABCD':
        for v,a in [(1200,300),(800,300),(1600,300),(1200,200),(1200,250)]+([(2400,300),(3200,300)] if phase in 'AB' else []):
            for d in ([0] if phase in 'AB' else [1,-1]):
                yield phase,d,v,a

def expected(d,v,i):
    delta=d*(1540 if not i else -533 if i%2 else 613) if d else (640,-640,-640,640)[i]
    rate=1200 if d and i%2 else v
    t=8 if d and i%2 else {800:5,1200:12,1600:16,2400:25,3200:35}[rate]
    return delta,rate,t

def require(cond,msg='Unplausible Daten'):
    if not cond: raise ValueError(msg)

class Link:
    def __init__(self,port,raw):
        self.p,self.raw=port,raw
    def send(self,s):
        self.raw.write('> '+s+'\n')
        self.p.write((s+'\n').encode())
    def read(self):
        end=time.monotonic()+7
        while time.monotonic()<end:
            x=self.p.readline(256)
            if not x:continue
            require(x.endswith(b'\n'),'Unvollständige Zeile')
            s=x.decode('ascii').strip()
            self.raw.write(s+'\n')
            if s:return s
        raise ValueError('Keine Antwort')
    def query(self,s):
        self.send(s)
        a=[]
        for _ in range(12):
            x=self.read()
            if x=='READY':return a
            a.append(x)
        raise ValueError('READY fehlt')
    def run(self,case,rows,measure):
        label,d,v,a=case
        check=self.query('check')
        require(check and check[0]=='CHECK OK' and any(x.startswith('stage=OK ') and x.endswith('GSTAT=0x00') for x in check),'Treiberprüfung fehlgeschlagen')
        self.send(f'trial {d} {v} {a}')
        n=5 if d else 4
        for i in range(n):
            line=self.read()
            require(line.startswith(f'RUN {i} '),line)
            data=dict(re.findall(r'(\w+)=([\w-]+)',line))
            delta,rate,t=expected(d,v,i)
            count,sent=int(data['n']),int(data['sent'])
            require(0<=count<=640 and 0<=sent<=abs(delta))
            require([int(data[k]) for k in ('delta','pps','ma','t')]==[delta,rate,a,t])
            kind='FREE' if not d else 'RELEASE' if i%2 else 'TOUCH'
            vals=[];last=0
            for j in range(count):
                idx,us,first,end,sg,settled=map(int,self.read().split(';'))
                rows.writerow([*case,i,kind,delta,rate,t,us,first,end,sg,settled])
                require(idx==i and last<=first<=end<=sent and 0<=sg<=510 and sg%2==0 and settled in (0,1))
                if settled: vals.append(sg)
                last=end
            status=self.read()
            if status.startswith('CUTOFF '):status=self.read()
            direction=self.read()
            result=self.read() if direction.startswith('start_IOIN=') else direction
            fault=result[5:] if result.startswith('FAIL ') else ''
            stop=data['stop']
            err=sent-(1460 if not i else 533) if kind=='TOUCH' else ''
            record=[*case,i,kind,delta,rate,t,sent,err,stop,min(vals,default=''),vals[-1] if vals else '',fault]
            measure.append(record)
            print(f'  {i+1}/{n} {kind} {sent} Pulse, SG min {record[-3]}, {stop} {fault}',flush=True)
            require(not int(data['timeout']) and not int(data['bad']) and status.startswith('stage=OK ') and status.endswith('GSTAT=0x00') and direction.endswith('start_DIR='+str(int(delta>0))),line+' '+status)
            if fault:
                require(fault in SOFT and self.read()=='READY',fault)
                return fault
            require(vals and ((kind=='TOUCH' and stop in ('SG_ZERO','SG_LOW') and sent==last<abs(delta) and vals[-1]<=2*t and (1375<=sent<=1532 if not i else 461<=sent<=605)) or
                    (kind!='TOUCH' and stop=='PULSE_LIMIT' and sent==abs(delta) and min(vals)>2*t)))
            if i==n-1:
                require(result=='DONE' and self.read()=='READY')
                return 'CANDIDATE' if d else 'COMPLETE'
            require(result==f'NEXT {i}')
            self.send(f'ACK {i}')

def ask(text,allowed):
    while True:
        val=input(text+' [ '+allowed+' / q=Ende ] ').strip().lower()
        if val=='q':raise KeyboardInterrupt
        if val in allowed.split():return val

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',default='COM5')
    parser.add_argument('--phases',default='ABCD',type=str.upper)
    parser.add_argument('--list',action='store_true')
    args=parser.parse_args()
    require(args.phases and set(args.phases)<=set('ABCD'))
    cases=[x for x in plan() if x[0] in args.phases]
    if args.list:
        for i,c in enumerate(cases):print(i+1,*c)
        return 0
    import serial
    root=pathlib.Path('logs')/datetime.datetime.now().strftime('test108_%Y%m%d_%H%M%S')
    root.mkdir(parents=True)
    print(root,'| Nur trockener Prüfstand unter Aufsicht. Bei Gefahr Motorversorgung trennen.')
    print('Keine Hände im Laufbereich. Last nur bei ausgeschalteter Motorversorgung ändern.')
    port=serial.Serial(None,115200,timeout=.4,write_timeout=.5)
    port.port=args.port
    port.dtr=port.rts=False
    rc=0
    with (root/'serial.txt').open('w',encoding='utf8') as raw,(root/'samples.csv').open('w',newline='') as sf,(root/'summary.csv').open('w',newline='') as out:
        rows=csv.writer(sf,delimiter=';')
        summary=csv.writer(out,delimiter=';')
        columns=['phase','side','pps','ma','index','kind','delta','actual_pps_set','threshold']
        rows.writerow(columns+['us','first','last','sg','settled'])
        summary.writerow(columns+['sent','offset','stop','minimum','last_sg','fault','result','visual'])
        try:
            port.open();time.sleep(2);port.reset_input_buffer()
            link=Link(port,raw)
            require(any('SGbench 1.0.8 |' in x for x in link.query('help')),'Firmware 1.0.8 fehlt')
            auto=False
            previous=''
            number=0
            retry=0
            while number<len(cases):
                case=cases[number]
                number+=1
                ph,d,v,a=case
                if ph!=previous:
                    auto=False;previous=ph
                    print('\nPhase',ph,'Anschlagvergleich' if d else 'Freier Weg ±72°',
                          'MIT leichter fest montierter Reibbremse' if ph in 'BD' else 'OHNE Bremse')
                print(f'{number}/{len(cases)}  {v} pps  {a} mA  Richtung {d:+d}')
                if not auto:
                    print('Nocke mittig (±3°), Weg frei, 12 V bereit. s überspringt diesen Fall.')
                    choice=ask('Weiter mit w.' if d else 'w startet diese Freifahrt und weitere derselben Phase bis zum ersten Fehler.','w s')
                    if choice=='s':
                        summary.writerow([*case]+['']*11+['SKIP','']);out.flush();retry=0;continue
                    auto=not d
                measure=[];result='ABORT';visual=''
                raw.write('CASE '+repr(case)+'\n')
                try:
                    result=link.run(case,rows,measure)
                    if result in SOFT:
                        auto=False
                        print('Testfall gestoppt. Vor Weiterfahrt Ursache prüfen und Mitte neu einstellen.')
                    if d:
                        visual=ask('Echte Kontakte beobachtet? 0 bis 3, u=unklar','0 1 2 3 u')
                        if result=='CANDIDATE':
                            result='OBSERVED_3' if visual=='3' else 'UNCONFIRMED'
                    elif not auto or number==len(cases) or cases[number][0]!=ph:
                        visual=ask('Bewegung wie erwartet und Mitte gehalten? j/n/u','j n u')
                    print(result)
                finally:
                    for m in measure:summary.writerow(m+[result,visual])
                    raw.write(f'RESULT {result} visual={visual}\n')
                    sf.flush();out.flush();raw.flush()
                if result in SOFT | {'UNCONFIRMED'} and retry<3:
                    auto=False
                    if ask('n=nächster Fall, r=Wiederholung nach Rücksetzen ('+str(3-retry)+' verfügbar)','n r')=='r':
                        number-=1
                        retry+=1
                        continue
                retry=0
                if auto:time.sleep(.6)
        except (KeyboardInterrupt,EOFError,ValueError,OSError,KeyError) as e:
            try:port.write(b'!\n')
            except Exception:pass
            print('STOP',e);raw.write('STOP '+str(e)+'\n');rc=1
        finally:port.close()
    with (root/'summary.csv').open() as f, (root/'vergleich.csv').open('w',newline='') as out:
        records=list(csv.DictReader(f,delimiter=';'))
        wr=csv.writer(out,delimiter=';')
        wr.writerow(['pps','ma','dir','free_min','brake_min','confirmed_event_max','gap','observed_events','missed','early'])
        for v,a in sorted(set((r['pps'],r['ma']) for r in records)):
            for d in (-1,1):
                group=[r for r in records if r['pps']==v and r['ma']==a and r['delta'] and int(r['delta'])*d>0]
                lows=[min([int(r['minimum']) for r in group if r['phase']==ph and r['minimum']],default=None) for ph in 'AB']
                hits=[int(r['last_sg']) for r in group if r['kind']=='TOUCH' and r['result']=='OBSERVED_3' and r['last_sg']]
                high=max(hits,default=None)
                gap=min(lows)-high if None not in lows and hits else None
                wr.writerow([v,a,d,*lows,high,gap,len(hits),sum(r['fault']=='MISSED' for r in group),sum(r['fault']=='EARLY' for r in group)])
    with zipfile.ZipFile(root.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for f in root.iterdir():z.write(f,f.name)
    print('Protokoll:',root.with_suffix('.zip'))
    return rc
if __name__=='__main__':sys.exit(main())
