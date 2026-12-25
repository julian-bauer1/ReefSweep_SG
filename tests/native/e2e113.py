"""Integration with mock GPIO and mock serial data. No hardware."""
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
from scripts import test113 as app
from e2e112 import BOARD, Port as LegacyPort


class Port(LegacyPort):
    def readline(self):
        data=self.proc.stdout.readline()
        if not data:
            raise RuntimeError('mock quit')
        return data.replace(b"1.0.15 |",b"1.0.13 |")


class Test113(unittest.TestCase):
    def execute(self,cls=Port):
        old=Path.cwd()
        with tempfile.TemporaryDirectory() as d,patch.dict(sys.modules,{'serial':types.SimpleNamespace(Serial=cls)}), \
             patch.object(sys,'argv',['test113.py','--centered']),patch.object(app.time,'sleep'), \
             contextlib.redirect_stdout(io.StringIO()):
            os.chdir(d)
            try:
                rc=app.main()
                with zipfile.ZipFile(next(Path('logs').glob('*.zip'))) as z:
                    return rc,{p:z.read(p).decode() for p in z.namelist()}
            finally:
                os.chdir(old)

    def test_all(self):
        rc,logs=self.execute()
        self.assertEqual(rc,0,logs['summary.csv'])
        self.assertIn('port=COM5',logs['serial.txt'])
        rows=list(csv.DictReader(io.StringIO(logs['comparison.csv']),delimiter=';'))
        self.assertEqual(len(rows),10)
        self.assertEqual({(r['mode'],int(r['backoff'])) for r in rows},
                         {(m,n) for m in 'BC' for n in (128,160,192,224,256)})
        self.assertTrue(all(r['result']=='OK' for r in rows))
        self.assertEqual(logs['serial.txt'].count('> ACK 0'),10)

    def test_all_late(self):
        class Offset(Port):
            def open(self):
                self.proc=subprocess.Popen([str(BOARD),'offset'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
                self.is_open=True
        rc,logs=self.execute(Offset)
        self.assertEqual(rc,0,logs['summary.csv'])
        rows=list(csv.DictReader(io.StringIO(logs['comparison.csv']),delimiter=';'))
        self.assertEqual(len(rows),10)
        self.assertTrue(all(r['result']=='LATE' and r['diff']=='64' for r in rows))

    def test_version(self):
        rc,logs=self.execute(LegacyPort)
        self.assertEqual(rc,1)
        self.assertNotIn('> drive',logs['serial.txt'])

    def test_bad_pause(self):
        class Fault(Port):
            def readline(self):
                return super().readline().replace(b'PAUSE mode=B',b'PAUSE mode=C')
        rc,logs=self.execute(Fault)
        self.assertEqual(rc,1)
        self.assertIn('pause or phase invalid',logs['summary.csv'])
        self.assertEqual(logs['serial.txt'].count('> release'),1)

    def test_limits(self):
        for d,expected in [(-41,'EARLY'),(-40,'OK'),(40,'OK'),(41,'LATE'),
                           (64,'LATE'),(96,'LATE'),(97,'OUT_OF_RANGE')]:
            self.assertEqual(app.classify(True,d),expected)
        self.assertEqual(app.classify(False,64),'MISSED')
