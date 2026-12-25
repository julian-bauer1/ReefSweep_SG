"""Feed the actual Python runner with replies from the compiled mock board."""
import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import zipfile
from scripts import test112

BOARD = Path('build/native/split112').resolve()


class Port:
    def __init__(self,*args,**kwargs):
        self.is_open = False

    def open(self):
        self.proc = subprocess.Popen([str(BOARD),'live'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.is_open = True

    def close(self):
        self.proc.stdin.close()
        self.proc.wait(timeout=2)
        self.proc.stdout.close()
        self.is_open = False

    def reset_input_buffer(self):
        pass

    def write(self, data):
        self.proc.stdin.write(data)
        self.proc.stdin.flush()

    def readline(self):
        data = self.proc.stdout.readline()
        if not data:
            raise RuntimeError('mock quit')
        return data.replace(b'1.0.14 |',b'1.0.12 |')  # replay the previous host protocol


class Test112(unittest.TestCase):
    def exercise(self,mode,port=Port):
        old = Path.cwd()
        with tempfile.TemporaryDirectory() as d, patch.dict(sys.modules,{'serial':types.SimpleNamespace(Serial=port)}), \
             patch.object(sys,'argv',['test112.py','--port','mock','--mode',mode,'--centered']), \
             patch.object(test112.time,'sleep'),contextlib.redirect_stdout(io.StringIO()):
            os.chdir(d)
            try:
                rc = test112.main()
                with zipfile.ZipFile(next(Path('logs').glob('*.zip'))) as z:
                    return rc,{p:z.read(p).decode() for p in z.namelist()}
            finally:
                os.chdir(old)

    def test_runs(self):
        for mode in 'ABC':
            with self.subTest(mode=mode):
                rc,logs = self.exercise(mode)
                self.assertEqual(rc,0,logs['summary.csv'])
                self.assertIn(';1400;1400;0;0;OK',logs['comparison.csv'])
                self.assertIn('final_'+mode,logs['samples.csv'])
                self.assertEqual(logs['serial.txt'].count('> ACK 0'),int(mode!='A'))
                self.assertIn('> seek -1550' if mode=='A' else '> split '+mode,logs['serial.txt'])

    def test_reject_bad_pause(self):
        class WrongPhase(Port):
            def readline(self):
                return super().readline().replace(b'PAUSE mode=C',b'PAUSE mode=B')
        rc,logs=self.exercise('C',WrongPhase)
        self.assertEqual(rc,1)
        self.assertIn('invalid pause',logs['summary.csv'])

    def test_version_gate(self):
        class Old(Port):
            def readline(self):
                return super().readline().replace(b'1.0.12',b'1.0.11')
        rc,logs=self.exercise('A',Old)
        self.assertEqual(rc,1)
        self.assertNotIn('> drive',logs['serial.txt'])
