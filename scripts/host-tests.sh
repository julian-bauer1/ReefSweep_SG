#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/native
"${CC:-gcc}" -std=c11 -Wall -Wextra -Werror -pedantic \
    -Ilib/reef_app/src -Ilib/reef_hal/src -Ilib/reef_core/src \
    lib/reef_core/src/reef_core/motion_planner.c \
    lib/reef_app/src/reef_app/{controller,cli}.c tests/native/test_bench.c \
    -o build/native/test_bench
./build/native/test_bench
