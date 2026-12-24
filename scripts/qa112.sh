#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/qa111.sh
bash -n scripts/run112.sh
g++ -std=c++11 -Wall -Wextra -Werror -Itests/native/mock112 -Iinclude -Isrc \
  -Ilib/reef_app/src -Ilib/reef_core/src -Ilib/reef_hal/src -Ilib/TMCStepper/src \
  -DREEFSWEEP_BOARD_D1_MINI -DREEFSWEEP_MOTOR_TMC2209 \
  tests/native/split112.cpp build/native/{m,c}.o -o build/native/split112
build/native/split112
python3 -m unittest discover -s tests/native -p e2e112.py
