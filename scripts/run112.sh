#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
port=""; mode=""; flash=no; centered=no
usage(){ echo 'bash scripts/run112.sh --port COM9 --mode A --centered [--flash]'; exit 2; }
while (($#)); do
    case "$1" in
        --port) [[ $# -ge 2 && -z "$port" ]] || usage; port="$2"; shift 2 ;;
        --mode) [[ $# -ge 2 && -z "$mode" ]] || usage; mode="$2"; shift 2 ;;
        --centered) centered=yes; shift ;;
        --flash) flash=yes; shift ;;
        *) usage ;;
    esac
done
[[ "$centered" == yes && "$mode" =~ ^[ABC]$ && -n "$port" && "$port" != -* ]] || usage
py=python
for exe in "$HOME/.venvs/platformio/Scripts/python.exe" "$HOME/.platformio/penv/Scripts/python.exe"; do
    if [[ -f "$exe" ]]; then py="$exe"; break; fi
done
args=(scripts/test112.py --port "$port" --mode "$mode" --centered)
"$py" "${args[@]}" --validate-only
if [[ "$flash" == yes ]]; then bash scripts/build-flash.sh --port "$port" --no-monitor; fi
exec "$py" "${args[@]}"
