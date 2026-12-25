#!/usr/bin/env bash
# One explicit command, no further operator prompts.
set -euo pipefail
cd "$(dirname "$0")/.."
port=COM5
[[ ${1:-} == --centered && $# == 1 ]] || { echo "bash scripts/run114.sh --centered"; exit 2; }
py=python
for exe in "$HOME/.venvs/platformio/Scripts/python.exe" "$HOME/.platformio/penv/Scripts/python.exe"; do
    if [[ -f "$exe" ]]; then py="$exe"; break; fi
done
args=(scripts/test114.py --port "$port" --centered)
"$py" "${args[@]}" --validate-only
echo "COM5 - SGbench 1.0.14 - build, upload, 10 round trips + random targets + recheck + center"
bash scripts/build-flash.sh --port "$port" --no-monitor
exec "$py" "${args[@]}"
