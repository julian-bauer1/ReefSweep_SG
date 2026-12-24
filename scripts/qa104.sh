#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
bash scripts/host-tests.sh
g++ -std=c++11 -Wall -Wextra -Werror -Ilib/reef_app/src -Ilib/reef_hal/src -Ilib/reef_core/src -Isrc tests/native/cal104.cpp -o build/native/cal104
build/native/cal104
python3 -m unittest discover -s tests/native
