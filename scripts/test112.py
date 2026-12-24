"""One independent comparison from the marked center. No automatic retry."""
import argparse
import csv
import datetime
import pathlib
import re
import sys
import time
import zipfile

if __package__:
    from .test111 import Bench, Link, TOL
else:
    from test111 import Bench, Link, TOL


def split(b, mode):
    link = b.link
    before = b.check()
    b.pos = None
    cmd = 'split ' + mode
    link.log.write('> ' + cmd + '\n')
    link.p.write((cmd+'\n').encode())
    lines = []
    for _ in range(700):
        s = link.read()
        if s == 'NEXT 0':
            break
        if s == 'READY' or s.startswith('FAIL'):
            raise RuntimeError('failed approach: ' + str(lines[-2:]))
        lines.append(s)
    else:
        raise RuntimeError('no split handshake')
    sent, hit, _ = b.decode('seek', 'approach_'+mode, -1200, before, lines)
    if hit or sent != 1200:
        raise RuntimeError('unexpected approach stop')
    phase = b.phase(lines)
    out = link.query('ACK 0')
    info = re.fullmatch(r'PAUSE mode=([BC]) ms=(\d+) phase=(\d+)',out[0] if out else '')
    if not info or info[1] != mode or not 600 <= int(info[2]) <= 750 or int(info[3]) != phase:
        raise RuntimeError('invalid pause or lost hold: ' + str(out[-3:]))
    return b.decode('seek','final_'+mode,-350,phase,out),int(info[2])


def run(b, mode, report):
    if mode not in ('A','B','C'):
        raise ValueError('invalid mode')
    b.first_home()
    for target in (1400,200,1400,200,1400):
        b.goto('warmup', target)
    if b.pos != 1400:
        raise RuntimeError('unexpected approach start')
    b.pos = None
    if mode == 'A':
        (sent,hit,data),pause = b.move('seek','final_A',-1550),''
        total = sent
    else:
        (sent,hit,data),pause = split(b,mode)
        total = 1200 + sent
    diff = total - 1400
    status = 'MISSED' if not hit else 'EARLY' if diff < -TOL else 'LATE' if diff > TOL else 'OK'
    report.writerow([mode,pause,1400,total,diff if hit else '',data[-1][1],status])
    b.summary.writerow(['final_'+mode,'total',1400,total,diff if hit else '',status])
    print(f'{mode}: {status}, total {total}/1400, motor disabled. Check cam visually.')
    if status != 'OK':
        raise RuntimeError(status + ' - position unknown, no retry')


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--port',required=True)
    parser.add_argument('--mode',choices=['A','B','C'],required=True)
    parser.add_argument('--centered',action='store_true',required=True)
    parser.add_argument('--validate-only',action='store_true')
    a = parser.parse_args()
    import serial
    if a.validate_only:
        return 0
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    root = pathlib.Path('logs') / f'test112_{a.mode}_{stamp}'
    root.mkdir(parents=True)
    port = serial.Serial(None,115200,timeout=.4,write_timeout=1)
    port.port = a.port
    port.dtr = port.rts = False
    rc = 1
    with (root/'serial.txt').open('w',encoding='utf8') as log, \
         (root/'samples.csv').open('w',newline='') as f, \
         (root/'summary.csv').open('w',newline='') as g, \
         (root/'comparison.csv').open('w',newline='') as h:
        rows,summary,report = [csv.writer(x,delimiter=';') for x in (f,g,h)]
        rows.writerow('step label cmd delta sent first last sg settled'.split())
        summary.writerow('label note expected sent diff result'.split())
        report.writerow('mode pause_before_restart_ms expected_total sent_total diff last_sg result'.split())
        log.write(f'mode={a.mode} pps=1200 ma=250 home=-1 centered=yes\n')
        try:
            port.open()
            time.sleep(2)
            port.reset_input_buffer()
            link = Link(port,log)
            if not any('SGbench 1.0.12 |' in x for x in link.query('help')):
                raise RuntimeError('firmware 1.0.12 missing')
            run(Bench(link,rows,summary,-1,250),a.mode,report)
            rc = 0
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


if __name__ == '__main__':
    sys.exit(main())
