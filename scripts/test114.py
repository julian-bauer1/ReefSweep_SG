"""Supervised continuous-current dry run. Validate each leg before ACK."""
import argparse
import csv
import datetime
import pathlib
import sys
import time
import zipfile
from statistics import median

if __package__:
    from .test111 import Link
else:
    from test111 import Link


def plan(widths):
    yield 'home',-1640,1280,1620,0
    for i in range(10):
        n=128+32*(i%5)
        for side,sign in [('right',1),('left',-1)]:
            yield 'release',sign*n,0,0,0
            yield side,sign*(3120-n),2760-n,3096-n,n
    seed,pos=114,0
    for i in range(4):
        seed=(1664525*seed+1013904223)&0xffffffff
        target=(seed>>8)%600+(480 if i%2 else 1700)
        yield 'random',target-pos,0,0,0
        pos=target
    yield 'rehome',-(pos+160),pos-96,pos+128,0
    for side,sign in [('right',1),('left',-1)]:
        yield 'release',sign*128,0,0,0
        yield side,sign*2992,2632,2968,128
    if len(widths)!=22:
        raise RuntimeError('missing widths')
    yield 'center',int(median(widths)/2+0.5),0,0,0


def send(link,cmd):
    link.log.write('> '+cmd+'\n')
    link.p.write((cmd+'\n').encode())


def run(link,samples,summary,travel):
    if not any('SGbench 1.0.14 |' in x for x in link.query('help')):
        raise RuntimeError('firmware 1.0.14 missing')
    checks=link.query('check')
    if not checks or checks[0]!='CHECK OK':
        raise RuntimeError('driver check failed')
    widths=[]
    send(link,'sweep114')
    for num,(name,delta,low,high,n) in enumerate(plan(widths),1):
        header=link.read().split()
        if len(header)!=10 or header[0]!='LEG':
            raise RuntimeError('bad leg header '+str(header))
        idx=int(header[1])
        cmd,sent,hit,width,phase,count,ok=map(int,header[3:])
        if not 0<=count<=640:
            raise RuntimeError('sample count')
        settled=[]
        for _ in range(count):
            prefix,*fields=link.read().split(';')
            first,last,sg,valid=map(int,fields)
            samples.writerow([idx,header[2],cmd,sent,first,last,sg,valid])
            if prefix!='S' or valid not in (0,1) or not 0<=first<=last<=sent or not 0<=sg<=510 or sg%2:
                raise RuntimeError('invalid SG data')
            if valid:
                settled.append(sg)
        diag=link.read()
        pins=link.read() if ok else ''
        valid=(idx==num and header[2]==name and cmd==delta and ok==1 and
               diag.startswith('stage=OK ') and diag.endswith('GSTAT=0x00') and
               pins.startswith('start_IOIN=') and pins.endswith('start_DIR='+str(int(delta>0))) and
               0<=phase<=1023 and settled and hit==int(bool(low)) and
               (settled[-1]==0)==bool(hit) and 0 not in settled[:-1] and
               (low<=sent<=high if low else sent==abs(delta)) and
               width==(n+sent if n else 0))
        if n and valid:
            widths.append(width)
            valid=max(widths)-min(widths)<=96
            travel.writerow([(len(widths)+1)//2,name,n,sent,width,width-2920,phase])
        summary.writerow([idx,header[2],cmd,sent,hit,width,phase,count,'OK' if valid else 'FAIL'])
        if not valid:
            raise RuntimeError(f'leg {num} {name} rejected, sent={sent}, SG stop={hit}, width={width}')
        if n:
            print(f'{len(widths)}/22 {name} {width} pulses',flush=True)
        if name!='center':
            if link.read()!=f'NEXT {num}':
                raise RuntimeError('missing ACK request')
            send(link,f'ACK {num}')
    if link.read()!='FINISH OK 51' or link.read()!='READY':
        raise RuntimeError('incomplete shutdown')
    print('DONE 10/10 + recheck. Median',median(widths),'center',sent,'pulses. Verify mark visually.')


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
    root=pathlib.Path('logs')/f'test114_{stamp}'
    root.mkdir(parents=True)
    port=serial.Serial(None,115200,timeout=.4,write_timeout=1)
    port.port=a.port
    port.dtr=port.rts=False
    rc=1
    with (root/'serial.txt').open('w',encoding='utf8') as log, \
         (root/'samples.csv').open('w',newline='') as f, \
         (root/'summary.csv').open('w',newline='') as g, \
         (root/'travel.csv').open('w',newline='') as h:
        samples,summary,travel=[csv.writer(x,delimiter=';') for x in (f,g,h)]
        samples.writerow('step label delta sent first last sg settled'.split())
        summary.writerow('step label delta sent hit width mscnt count result'.split())
        travel.writerow('round side release seek total diff_from_2920 mscnt'.split())
        log.write(f'port={a.port} pps=1200 ma=250 centered=yes seed=114\n')
        try:
            port.open()
            time.sleep(2)
            port.reset_input_buffer()
            run(Link(port,log),samples,summary,travel)
            rc=0
        except (Exception,KeyboardInterrupt) as e:
            if port.is_open:
                try:
                    port.write(b'!\n')
                except Exception:
                    pass
            summary.writerow(['','abort','','','','','','',repr(e)])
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
