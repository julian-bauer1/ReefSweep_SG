#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for exe in "$HOME/.venvs/platformio/Scripts/python.exe" "$HOME/.platformio/penv/Scripts/python.exe"; do
    if [[ -f "$exe" ]]; then exec "$exe" scripts/test109.py "$@"; fi
done
exec python scripts/test109.py "$@"
