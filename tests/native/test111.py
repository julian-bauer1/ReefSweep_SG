"""Simulated serial protocol only. No driver or mechanical model."""
import csv, io, random, unittest, contextlib
from types import SimpleNamespace
from scripts.test111 import Bench, run

class Link:
    def __init__(self, side, fault=''):
        self.side, self.fault = side, fault
        self.pos, self.phase, self.moves = 1460, 98, 0
    def query(self, cmd):
        if cmd == 'check':
            return ['CHECK OK', f'MSCNT {self.phase}']
        kind, delta, speed, ma = cmd.split()
        assert speed == '1200' and ma == '250'
        delta = int(delta)
        self.moves += 1
        direction = -self.side * (1 if delta>0 else -1)
        dist = 2920-self.pos if direction>0 else self.pos
        n = abs(delta)
        assert 0 < n <= 3200
        hit = kind=='seek' and n>dist
        if self.moves == 2 and self.fault == 'miss':
            hit = False
        if hit:
            n = dist
        if self.moves == 2 and self.fault == 'early':
            n = 400
        if self.moves == 4 and self.fault == 'free':
            n, hit = 350, True
        if self.moves == 10 and self.fault == 'late':
            n += 41
        self.pos += direction*n
        self.phase = (self.phase + (n if delta>0 else -n)*16 + (6 if self.moves==1 else 0))%1024
        if self.moves == 2 and self.fault == 'uart':
            return ['END FAIL sent=0']
        return [f'S;{n-12};{n-1};{0 if hit else 40};1',f'MSCNT {self.phase}',
                'END '+('STOP' if hit else 'OK')+f' sent={n}']

class Test(unittest.TestCase):
    def exercise(self, side, fault='', count=5):
        self.link = Link(side, fault)
        self.b = Bench(self.link,csv.writer(io.StringIO()),csv.writer(io.StringIO()),side,250)
        with contextlib.redirect_stdout(io.StringIO()):
            run(self.b,random.Random(1),SimpleNamespace(cycles=count))
    def test_roundtrip(self):
        for side in (-1,1):
            for count in (5,30):
                self.exercise(side,count=count)
                self.assertEqual(self.b.travel,2920)
                self.assertEqual(self.link.pos,1460)
    def test_fault(self):
        for fault,num in [('early',2),('miss',2),('uart',2),('free',4),('late',10)]:
            with self.subTest(fault=fault):
                with self.assertRaises(RuntimeError):
                    self.exercise(-1,fault)
                self.assertEqual(self.link.moves,num)
                self.assertIsNone(self.b.pos)
