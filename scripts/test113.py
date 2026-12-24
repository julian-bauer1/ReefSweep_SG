"""One supervised COM5 run. Independent, bounded contact/release pairs."""
import argparse
import csv
import datetime
import pathlib
import re
import sys
import time
import zipfile

if __package__:
    from .test111 import Bench, Link
else:
    from test111 import Bench, Link

# B disables ENN at contact, C holds through direction change. Alternate order.
PLAN = [(d,m) for i,d in enumerate((128,160,192,224,256)) for m in ('BC' if i%2==0 else 'CB')]


def classify(hit,diff):
    if not hit:
        return 'MISSED'
    if diff < -40:
        return 'EARLY'
    if diff > 96:
        return 'OUT_OF_RANGE'
    return 'LATE' if diff > 40 else 'OK'


def pair(b, mode, n, label):
    before = b.check()
    link = b.link
    cmd = f'release {mode} {n}'
    link.log.write('> '+cmd+'\n')
    link.p.write((cmd+'\n').encode())
    lines = []
    for _ in range(700):
        s = link.read()
        if s == 'NEXT 0':
            break
        if s == 'READY' or s.startswith('FAIL'):
            raise RuntimeError('approach rejected '+str(lines[-3:]))
        lines.append(s)
    else:
        raise RuntimeError('missing NEXT')
    sent,hit,_ = b.decode('seek',label+'_approach',-1528,before,lines)
    status = classify(hit,sent-1400)
    b.summary.writerow([label,'approach',1400,sent,sent-1400,status])
    if status not in ('OK','LATE'):
        raise RuntimeError('invalid approach')
    contact = b.phase(lines)
    out = link.query('ACK 0')
    info = re.fullmatch(r'PAUSE mode=([BC]) ms=(\d+) phase=(\d+)',out[0] if out else '')
    if not info or info[1]!=mode or not 350<=int(info[2])<=500 or int(info[3])!=contact:
        raise RuntimeError('pause or phase invalid '+str(out[-3:]))
    released,stop,_ = b.decode('seek',label+'_release',n,contact,out)
    if stop or released!=n:
        raise RuntimeError('release failed')
    return sent,contact,int(info[2]),b.phase(out)


def run(b, report):
    print('Homing and warmup',flush=True)
    b.first_home()
    for target in (1400,200,1400,200,1400):
        b.goto('warmup',target)
    if b.pos!=1400:
        raise RuntimeError('warmup incomplete')
    b.pos=None
    for i,(n,mode) in enumerate(PLAN,1):
        label=f'{i:02d}_{mode}_{n}'
        print(f'{i}/10 {n} pulses, '+('enabled' if mode=='C' else 'disabled')+' at contact',flush=True)
        sent,contact,pause,released=pair(b,mode,n,label)
        before=b.check()
        if before!=released:
            raise RuntimeError('phase changed before return')
        cap=n+128
        out=b.link.query(f'seek -{cap} 1200 250')
        returned,hit,data=b.decode('seek',label+'_return',-cap,before,out)
        diff=returned-n
        status=classify(hit,diff)
        report.writerow([i,mode,n,sent,sent-1400,contact,pause,released,before,
                         b.phase(out),returned,diff if hit else '',data[-1][1],status])
        b.summary.writerow([label,'return',n,returned,diff if hit else '',status])
        print(f'  {status} {returned}/{n}',flush=True)
        if status not in ('OK','LATE'):
            raise RuntimeError('return '+status)
        # No cumulative position estimate. Leave the stop and approach anew.
        count,early,_=b.move('seek',label+'_away',1400)
        if early or count!=1400:
            raise RuntimeError('unexpected stop leaving home')


def main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--port',default='COM5')
    parser.add_argument('--centered',action='store_true',required=True)
    parser.add_argument('--validate-only',action='store_true')
    a=parser.parse_args()
    import serial
    if a.validate_only:
        return 0
    stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    root=pathlib.Path('logs')/f'test113_{stamp}'
    root.mkdir(parents=True)
    port=serial.Serial(None,115200,timeout=.4,write_timeout=1)
    port.port=a.port
    port.dtr=port.rts=False
    rc=1
    with (root/'serial.txt').open('w',encoding='utf8') as log, \
         (root/'samples.csv').open('w',newline='') as f, \
         (root/'summary.csv').open('w',newline='') as g, \
         (root/'comparison.csv').open('w',newline='') as h:
        rows,summary,report=[csv.writer(x,delimiter=';') for x in (f,g,h)]
        rows.writerow('step label cmd delta sent first last sg settled'.split())
        summary.writerow('label note expected sent diff result'.split())
        report.writerow('case mode backoff approach approach_diff mscnt_contact pause_ms mscnt_release mscnt_before_return mscnt_return returned diff last_sg result'.split())
        log.write(f'port={a.port} pps=1200 ma=250 side=-1 centered=yes\n')
        try:
            port.open()
            time.sleep(2)
            port.reset_input_buffer()
            link=Link(port,log)
            if not any('SGbench 1.0.13 |' in x for x in link.query('help')):
                raise RuntimeError('firmware 1.0.13 missing')
            run(Bench(link,rows,summary,-1,250),report)
            print('DONE 10/10. Check final position visually. LATE is recorded, not corrected.')
            rc=0
        except (Exception,KeyboardInterrupt) as e:
            if port.is_open:
                try:
                    port.write(b'!\n')
                except Exception:
                    pass
            summary.writerow(['abort','','','','',repr(e)])
            print('STOP:',repr(e))
            log.write('STOP '+repr(e)+'\n')
        finally:
            port.close()
    with zipfile.ZipFile(root.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for path in root.iterdir():
            z.write(path,path.name)
    print('Log:',root.with_suffix('.zip'))
    return rc


if __name__=='__main__':
    sys.exit(main())
