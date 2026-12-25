#!/usr/bin/env bash
# One explicit command, no further operator prompts.
set -euo pipefail
cd "$(dirname "$0")/.."
port=COM5
[[ ${1:-} == --centered && $# == 1 ]] || { echo "bash scripts/run115.sh --centered"; exit 2; }
py=python
for exe in "$HOME/.venvs/platformio/Scripts/python.exe" "$HOME/.platformio/penv/Scripts/python.exe"; do
    if [[ -f "$exe" ]]; then py="$exe"; break; fi
done
args=(scripts/test115.py --port "$port" --centered)
"$py" "${args[@]}" --validate-only
echo "COM5 - SGbench 1.0.15 - build, upload, 50 cycles + 30 cold starts (about 12 min)"
bash scripts/build-flash.sh --port "$port" --no-monitor
exec "$py" "${args[@]}"
