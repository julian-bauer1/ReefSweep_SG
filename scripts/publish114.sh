#!/usr/bin/env bash
# Run manually from a patched checkout only. Never called by the test.
set -euo pipefail
cd "$(dirname "$0")/.."
fail() { echo "$1" >&2; exit 1; }
[[ "$(git branch --show-current)" == main ]] || fail 'Bitte im bestehenden main-Branch ausführen.'
case "$(git remote get-url --push origin)" in
  https://github.com/julian-bauer1/ReefSweep_SG|https://github.com/julian-bauer1/ReefSweep_SG.git|git@github.com:julian-bauer1/ReefSweep_SG.git) ;;
  *) fail 'Unerwartetes Ziel für origin. Kein Push.' ;;
esac
git diff --cached --quiet || fail 'Es sind bereits Änderungen vorgemerkt. Bitte zuerst git status prüfen.'
git show-ref --verify --quiet refs/tags/v1.0.14 && fail 'Lokaler Tag v1.0.14 existiert bereits.'
remote=$(git ls-remote origin refs/heads/main refs/tags/v1.0.14)
[[ "$remote" != *refs/tags/v1.0.14* ]] || fail 'Remote-Tag v1.0.14 existiert bereits.'
[[ "$remote" == "$(git rev-parse HEAD)"$'\trefs/heads/main' ]] || fail 'Lokal und origin/main sind nicht auf demselben Stand.'
files=(
  AGENTS.md README.md docs/Git.md docs/Messdaten.md docs/README.md
  docs/tests/Ergebnisse.md docs/tests/Beide114.md include/reef/version.h measurements/index.csv
  measurements/v1.0.13/test113_20261224_152327_127975/{comparison.csv,samples.csv,serial.txt,summary.csv}
  scripts/{publish114.sh,qa114.sh,run114.sh,test114.py} src/main.cpp src/sweep114.h
  src/platform/stepper_tmc2209.{cpp,h} tests/native/{e2e112.py,e2e113.py,e2e114.py,split112.cpp}
  tests/native/mock112/{Arduino.h,TMCStepper.h} tools/replay113.py
)
git add -- "${files[@]}"
git diff --cached --stat
git commit -m "SGbench 1.0.14: Beide Anschläge bei durchgehender Bestromung" \
           -m "Zehn Doppelwege, Zwischenziele und Kontrollrunde auf COM5. Messreihe 1.0.13 mit Rohdaten und Auswertung."
git tag -a v1.0.14 -m "SGbench 1.0.14 - Beidseitige Wegmessung mit aktivem Haltestrom"
git push --atomic origin main refs/tags/v1.0.14
git status --short --branch
