#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/qa112.sh
python3 tools/replay112.py
bash -n scripts/run113.sh
python3 -m unittest discover -s tests/native -p e2e113.py
