#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/qa106.sh
g++ -std=c++11 -Wall -Wextra -Werror -Ilib/reef_app/src -Ilib/reef_hal/src -Ilib/reef_core/src -Isrc tests/native/cycle107.cpp -o build/native/cycle107
python3 - <<'PY'
from scripts.cal107 import series
import subprocess,io,contextlib
class Mock:
    def write(self,s):self.sent.append(s)
for blocks,mode in [(0,0),(2,0),(30,1),(3,2),(1,3),(2,4)]:
    p=Mock()
    p.sent=[]
    p.readline=io.BytesIO(subprocess.check_output(['build/native/cycle107',str(blocks),str(mode)])).readline
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            data=series(p,io.StringIO(),io.StringIO(),blocks)
        assert data['blocks']==blocks and mode not in (2,3)
        assert p.sent[3:]==[f'ACK {i}\n'.encode() for i in range(data['runs']-1)]
    except ValueError as ex:
        assert (mode,str(ex)) in [(2,'FAIL SCATTER'),(3,'FAIL POSITION_LOST')],ex
    print('PASS',blocks,mode,len(p.sent)-2)
PY
