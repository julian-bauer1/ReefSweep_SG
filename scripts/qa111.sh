#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/qa108.sh
python3 tools/measurements.py >/dev/null
python3 tools/replay109.py
python3 -m unittest discover -s tests/native -p test111.py
bash -n scripts/run111.sh
