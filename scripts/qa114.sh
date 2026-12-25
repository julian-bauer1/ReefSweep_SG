#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/qa113.sh
python3 tools/replay113.py
bash -n scripts/run114.sh
python3 -m unittest discover -s tests/native -p e2e114.py
bash -n scripts/publish114.sh
