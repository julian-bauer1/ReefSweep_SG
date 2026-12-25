#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/qa113.sh
python3 tools/replay113.py
python3 tools/measurements.py >/dev/null
bash -n scripts/run115.sh
python3 -m unittest discover -s tests/native -p e2e115.py
