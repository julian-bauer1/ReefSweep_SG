#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
bash scripts/host-tests.sh
g++ -std=c++11 -Wall -Wextra -Werror -Ilib/reef_app/src -Ilib/reef_hal/src -Ilib/reef_core/src -Isrc tests/native/cal105.cpp -o build/native/cal105
build/native/cal105
g++ -std=c++11 -Ilib/TMCStepper/src tests/native/crc.cpp -o build/native/test_crc
build/native/test_crc
python3 -m unittest discover -s tests/native
