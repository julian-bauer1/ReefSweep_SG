#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
port=""
monitor=true
build_only=false
usage() { echo 'bash scripts/build-flash.sh --port COM9 [--no-monitor]  |  --build-only'; }
while (($#)); do
    case "$1" in
        -p|--port) [[ $# -ge 2 && -n "$2" && "$2" != -* ]] || { usage; exit 2; }
            port="$2"; shift 2 ;;
        --no-monitor) monitor=false; shift ;;
        --build-only) build_only=true; shift ;;
        --help|-h) usage; exit 0 ;;
        *) usage; exit 2 ;;
    esac
done
pio=(bash scripts/pio.sh)
if [[ "$build_only" == true ]]; then
    exec "${pio[@]}" run -e d1_mini_stepper
fi
if [[ -z "$port" ]]; then usage; exit 2; fi
echo "SGbench replaces the current D1 mini application on $port."
"${pio[@]}" run -e d1_mini_stepper -t upload --upload-port "$port"
echo "Upload complete. No motion at startup."
if [[ "$monitor" == true ]]; then
    exec "${pio[@]}" device monitor -p "$port" -b 115200 --eol LF --echo
fi
