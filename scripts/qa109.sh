#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/qa107.sh
flags=(-Ilib/reef_app/src -Ilib/reef_hal/src -Ilib/reef_core/src -Isrc)
gcc -std=c11 "${flags[@]}" -c lib/reef_core/src/reef_core/motion_planner.c -o build/native/m.o
gcc -std=c11 "${flags[@]}" -c lib/reef_app/src/reef_app/controller.c -o build/native/c.o
g++ -std=c++11 -Wall -Wextra -Werror "${flags[@]}" tests/native/trial109.cpp build/native/{m,c}.o -o build/native/t109
python3 - <<'PY'
from scripts.test109 import *
import subprocess,io,contextlib
class Stub:
    def write(self,s):self.sent.append(s)
def run(case,mode):
    p=Stub()
    p.sent=[]
    p.readline=io.BytesIO(subprocess.check_output(['build/native/t109',*map(str,case[1:]),str(mode)])).readline
    m=[]
    with contextlib.redirect_stdout(io.StringIO()):
        result=Link(p,io.StringIO()).run(case,csv.writer(io.StringIO()),m)
    assert len(p.sent)==1+len(m)
    return result,len(m)
total=0
for c in plan():
    status,n=run(c,0)
    assert status==('CANDIDATE' if c[1] else 'COMPLETE')
    total+=n
    assert run(c,1)[0]==('EARLY' if c[1] else 'FREE_LOAD')
    if c[1]:
        assert run(c,2)[0]=='MISSED'
        assert run(c,3)[0]=='RELEASE_LOAD'
    try: run(c,4)
    except ValueError:pass
    else: raise AssertionError
for d in (-2,2):
    case=("FAST",d,3200,300)
    assert run(case,0)==("CANDIDATE",1) and run(case,1)==("EARLY",1) and run(case,2)==("MISSED",1)
print("PASS: FAST both directions, candidate, early and pulse cap")
assert total==76
print('PASS: 16 trial cases, 76 planned moves, free-load, early, missed, release, driver faults')
PY
python3 tests/native/e2e109.py
