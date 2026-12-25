"""Feed actual ACKs to the host-compiled firmware with simulated pins."""
import contextlib
import csv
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
from scripts import test115 as app
from e2e112 import BOARD, Port as LegacyPort


class Port(LegacyPort):
    mode='sweep'

    def open(self):
        self.proc=subprocess.Popen([str(BOARD),self.mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.is_open=True

    def readline(self):
        data=self.proc.stdout.readline()
        if not data:
            raise RuntimeError('mock quit')
        return data


class Test115(unittest.TestCase):
    def execute(self,cls=Port):
        old=Path.cwd()
        with tempfile.TemporaryDirectory() as d,patch.dict(sys.modules,{'serial':types.SimpleNamespace(Serial=cls)}), \
             patch.object(sys,'argv',['test115.py','--centered']),patch.object(app.time,'sleep'), \
             contextlib.redirect_stdout(io.StringIO()):
            os.chdir(d)
            try:
                rc=app.main()
                with zipfile.ZipFile(next(Path('logs').glob('*.zip'))) as z:
                    return rc,{p:z.read(p).decode() for p in z.namelist()}
            finally:
                os.chdir(old)

    def check_ok(self,cls):
        rc,logs=self.execute(cls)
        self.assertEqual(rc,0,logs['summary.csv'][-600:])
        rows=list(csv.DictReader(io.StringIO(logs['summary.csv']),delimiter=';'))
        self.assertEqual(len(rows),302+30*2)
        self.assertEqual(sum(x['label']=='rehome' for x in rows),50)
        self.assertEqual(logs['serial.txt'].count('> ACK '),301+30)
        self.assertEqual(logs['serial.txt'].count('> init115 '),30)
        return rows

    def test_full_run(self):
        rows=self.check_ok(Port)
        self.assertEqual({x['early'] for x in rows},{'0'})

    def test_stale_interrupts(self):
        class Stale(Port):
            mode='stale'
        rows=self.check_ok(Stale)
        self.assertGreater(int(rows[301]['early']),300)

    def test_fault_is_reported(self):
        class Fault(Port):
            def readline(self):
                return super().readline().replace(b'fault=none',b'fault=sg-crc')
        rc,logs=self.execute(Fault)
        self.assertEqual(rc,1)
        self.assertIn('sg-crc',logs['summary.csv'])

    def test_version(self):
        class Old(Port):
            def readline(self):
                return super().readline().replace(b'1.0.15 |',b'1.0.14 |')
        rc,logs=self.execute(Old)
        self.assertEqual(rc,1)
        self.assertNotIn('> sweep115',logs['serial.txt'])
