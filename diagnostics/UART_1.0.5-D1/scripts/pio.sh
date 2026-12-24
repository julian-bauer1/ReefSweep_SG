#!/usr/bin/env bash
set -euo pipefail

# Git Bash wrapper; no PATH changes and no VS Code required.
if [[ -n "${PIO_EXE:-}" ]]; then
    exec "$PIO_EXE" "$@"
fi
if command -v pio >/dev/null 2>&1; then
    exec pio "$@"
fi
for binary in \
    "$HOME/.platformio/penv/Scripts/pio.exe" \
    "$HOME/.venvs/platformio/Scripts/pio.exe"; do
    if [[ -f "$binary" ]]; then
        exec "$binary" "$@"
    fi
done
printf '%s\n' 'ERROR: PlatformIO CLI not found.' >&2
printf '%s\n' 'On Windows PowerShell, install CLI with:' >&2
printf '%s\n' '  py -3 -m venv "$HOME\.venvs\platformio"' >&2
printf '%s\n' '  & "$HOME\.venvs\platformio\Scripts\python.exe" -m pip install -U platformio' >&2
exit 127
