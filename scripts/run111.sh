#!/usr/bin/env bash
# Build, flash and test in one go:  bash scripts/run111.sh --port COM9 --centered
set -euo pipefail
cd "$(dirname "$0")/.."
port=""; args=("$@")
[[ " $* " == *" --centered "* ]] || { echo "Confirm centered dry bench with --centered"; exit 2; }
while (($#)); do
    if [[ "$1" == "--port" && $# -ge 2 ]]; then port="$2"; fi
    shift
done
[[ -n "$port" ]] || { echo 'bash scripts/run111.sh --port COM9 [--home 1] [--ma 250] [--cycles 5] --centered'; exit 2; }
bash scripts/build-flash.sh --port "$port" --no-monitor
for exe in "$HOME/.venvs/platformio/Scripts/python.exe" "$HOME/.platformio/penv/Scripts/python.exe"; do
    if [[ -f "$exe" ]]; then exec "$exe" scripts/test111.py "${args[@]}"; fi
done
exec python scripts/test111.py "${args[@]}"
