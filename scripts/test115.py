"""Supervised dry run: 50 powered reference cycles, then repeated cold starts."""
import argparse
import csv
import datetime
import pathlib
import sys
import time
import zipfile

if __package__:
    from .test111 import Link
else:
    from test111 import Link

CYCLES = 50


def sweep_plan(state):
    """Same move order as the firmware. state collects the measured widths."""
    yield 'home', -1640, 1280, 1620, 0
    center = 0
    for i in range(CYCLES):
        n = 128 + 32 * (i % 5)
        for side, sign in (('right', 1), ('left', -1)):
            yield 'release', sign * n, 0, 0, 0
            yield side, sign * (3120 - n), 2760 - n, 3096 - n, n
        center = (state['widths'][-2] + state['widths'][-1] + 2) // 4
        state['center'] = center
        yield 'center', center, 0, 0, 0
        yield 'rehome', -(center + 160), center - 96, center + 128, 0
    yield 'center', center, 0, 0, 0


def init_plan(center):
    yield 'home', -1640, 1280, 1620, 0
    yield 'center', center, 0, 0, 0


def send(link, cmd):
    link.log.write('> ' + cmd + '\n')
    link.p.write((cmd + '\n').encode())


def run_block(link, cmd, kind, plan, total, block, state, samples, summary):
    checks = link.query('check')
    if not checks or checks[0] != 'CHECK OK':
        raise RuntimeError('driver check failed: ' + ' | '.join(checks))
    send(link, cmd)
    for num, (name, delta, low, high, n) in enumerate(plan, 1):
        header = link.read().split()
        if len(header) != 10 or header[0] != 'LEG':
            raise RuntimeError('bad leg header ' + str(header))
        cmd_delta, sent, hit, width, phase, count, ok = map(int, header[3:])
        if not 0 <= count <= 640:
            raise RuntimeError('sample count')
        settled = []
        for _ in range(count):
            prefix, *fields = link.read().split(';')
            first, last, sg, valid = map(int, fields)
            samples.writerow([block, num, name, cmd_delta, sent, first, last, sg, valid])
            if prefix != 'S' or valid not in (0, 1) or not 0 <= first <= last <= sent or not 0 <= sg <= 510 or sg % 2:
                raise RuntimeError('invalid SG data')
            if valid:
                settled.append(sg)
        diag = link.read().split()
        if len(diag) != 4 or diag[0] != 'DIAG':
            raise RuntimeError('missing DIAG ' + str(diag))
        info = dict(x.split('=', 1) for x in diag[1:])
        stage = link.read()
        pins = link.read() if ok else ''
        good = (int(header[1]) == num and header[2] == name and cmd_delta == delta and ok == 1
                and info['fault'] == 'none'
                and stage.startswith('stage=OK ') and stage.endswith('GSTAT=0x00')
                and pins.startswith('start_IOIN=') and pins.endswith('start_DIR=' + str(int(delta > 0)))
                and 0 <= phase <= 1023 and bool(settled) and hit == int(bool(low))
                and (settled[-1] == 0) == bool(hit) and 0 not in settled[:-1]
                and (low <= sent <= high if low else sent == abs(delta))
                and width == (n + sent if n else 0))
        if good and n:
            state['widths'].append(width)
            good = max(state['widths']) - min(state['widths']) <= 96
        summary.writerow([block, num, name, cmd_delta, sent, hit, width, phase, count,
                          info['early'], info['early_us'], info['fault'], stage.split()[0],
                          'OK' if good else 'FAIL'])
        if not good:
            why = info['fault'] if info['fault'] != 'none' else 'host check'
            raise RuntimeError(f'{block} leg {num} {name}: {why}, sent={sent}, hit={hit}, {stage}')
        if name == 'rehome':
            print(f'  cycle {(num - 1) // 6}/{CYCLES}: widths {state["widths"][-2]} {state["widths"][-1]}'
                  f', rehome {sent - state["center"]:+d}, early irq {info["early"]}', flush=True)
        if num < total:
            if link.read() != f'NEXT {num}':
                raise RuntimeError('missing ACK request')
            send(link, f'ACK {num}')
    finish = link.read().split()
    if finish[:4] != ['FINISH', kind, 'OK', str(total)] or link.read() != 'READY':
        raise RuntimeError('incomplete shutdown: ' + ' '.join(finish))
    return int(finish[4].split('=')[1])


def run(link, samples, summary, inits):
    if not any('SGbench 1.0.15 |' in x for x in link.query('help')):
        raise RuntimeError('firmware 1.0.15 missing')
    state = {'widths': [], 'center': 0}
    print(f'1/2 {CYCLES} powered reference cycles (about 10 minutes)')
    early = run_block(link, 'sweep115', 'sweep', sweep_plan(state), 6 * CYCLES + 2,
                      'sweep', state, samples, summary)
    center = state['center']
    widths = state['widths']
    print(f'  widths {min(widths)}..{max(widths)}, early irq {early}')
    print(f'2/2 {inits} cold starts (power off between them)')
    for i in range(1, inits + 1):
        time.sleep(.5)
        n = run_block(link, f'init115 {center}', 'init', init_plan(center), 2,
                      f'init{i}', state, samples, summary)
        early += n
        print(f'  start {i}/{inits} OK, early irq {n}', flush=True)
    print(f'DONE. {CYCLES} cycles and {inits} cold starts OK. Early hold interrupts: {early}.'
          ' Verify the center mark visually.')


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--port', default='COM5')
    parser.add_argument('--centered', action='store_true', required=True)
    parser.add_argument('--inits', type=int, default=30)
    parser.add_argument('--validate-only', action='store_true')
    a = parser.parse_args()
    import serial
    if a.validate_only:
        return 0
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    root = pathlib.Path('logs') / f'test115_{stamp}'
    root.mkdir(parents=True)
    port = serial.Serial(None, 115200, timeout=.4, write_timeout=1)
    port.port = a.port
    port.dtr = port.rts = False
    rc = 1
    with (root / 'serial.txt').open('w', encoding='utf8') as log, \
         (root / 'samples.csv').open('w', newline='') as f, \
         (root / 'summary.csv').open('w', newline='') as g:
        samples, summary = [csv.writer(x, delimiter=';') for x in (f, g)]
        samples.writerow('block step label delta sent first last sg settled'.split())
        summary.writerow('block step label delta sent hit width mscnt count early early_us fault stage result'.split())
        log.write(f'port={a.port} pps=1200 ma=250 centered=yes cycles={CYCLES} inits={a.inits}\n')
        try:
            port.open()
            time.sleep(2)
            port.reset_input_buffer()
            run(Link(port, log), samples, summary, a.inits)
            rc = 0
        except (Exception, KeyboardInterrupt) as e:
            if port.is_open:
                try:
                    port.write(b'!\n')
                except Exception:
                    pass
            summary.writerow(['', '', 'abort'] + [''] * 10 + [repr(e)])
            print('STOP:', repr(e))
            log.write('STOP ' + repr(e) + '\n')
        finally:
            port.close()
    with zipfile.ZipFile(root.with_suffix('.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for path in root.iterdir():
            z.write(path, path.name)
    print('Log:', root.with_suffix('.zip'))
    return rc


if __name__ == '__main__':
    sys.exit(main())
