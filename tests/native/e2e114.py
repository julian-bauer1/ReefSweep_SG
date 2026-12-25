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
from scripts import test114 as app
from e2e112 import BOARD, Port as LegacyPort


class Port(LegacyPort):
    def open(self):
        self.proc=subprocess.Popen([str(BOARD),'sweep'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.is_open=True

    def readline(self):
        data=self.proc.stdout.readline()
        if not data:
            raise RuntimeError('mock quit')
        return data


class Test114(unittest.TestCase):
    def execute(self,cls=Port):
        old=Path.cwd()
        with tempfile.TemporaryDirectory() as d,patch.dict(sys.modules,{'serial':types.SimpleNamespace(Serial=cls)}), \
             patch.object(sys,'argv',['test114.py','--centered']),patch.object(app.time,'sleep'), \
             contextlib.redirect_stdout(io.StringIO()):
            os.chdir(d)
            try:
                rc=app.main()
                with zipfile.ZipFile(next(Path('logs').glob('*.zip'))) as z:
                    return rc,{p:z.read(p).decode() for p in z.namelist()}
            finally:
                os.chdir(old)

    def test_sweep(self):
        rc,logs=self.execute()
        self.assertEqual(rc,0,logs['summary.csv'][-450:])
        rows=list(csv.DictReader(io.StringIO(logs['travel.csv']),delimiter=';'))
        self.assertEqual(len(rows),22)
        self.assertEqual([x['side'] for x in rows],['right','left']*11)
        self.assertEqual(logs['serial.txt'].count('> ACK '),50)
        self.assertIn('port=COM5',logs['serial.txt'])
        self.assertIn('51;center;',logs['summary.csv'])
        self.assertEqual(logs['summary.csv'].count(';random;'),4)

    def test_wrong_ack_index(self):
        class Broken(Port):
            def readline(self):
                return super().readline().replace(b'NEXT 2\n',b'NEXT 3\n')
        rc,logs=self.execute(Broken)
        self.assertEqual(rc,1)
        self.assertEqual(logs['serial.txt'].count('> ACK '),1)

    def test_version(self):
        class Old(Port):
            def readline(self):
                return super().readline().replace(b'1.0.14 |',b'1.0.13 |')
        rc,logs=self.execute(Old)
        self.assertEqual(rc,1)
        self.assertNotIn('> sweep114',logs['serial.txt'])
