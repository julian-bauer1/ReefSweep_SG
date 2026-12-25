# Git-Historie und Veröffentlichung

Die Tags v1.0.0 bis v1.0.9 sind rekonstruiert. Ein Commit pro vorgefundenem Quellstand enthält jeweils das Prüfstandsprojekt einschließlich vorhandener Binärdateien. Zeitstempel und Importidentität gehören zur Rekonstruktion. Es gibt keine überlieferten Einzelcommits der ursprünglichen Entwicklung. Build-Caches sind ausgeschlossen, lokale Pfade in Prüfprotokollen gekürzt. Die UART-Diagnose 1.0.5-D1 liegt zusätzlich unter diagnostics. Dokumentation und Messdaten sind nach den Versionsständen auf main hinzugefügt.

## Ergänzungen

| Tag | Inhalt |
|---|---|
| v1.0.9 | Bisherige Entwicklung inklusive 360°-Versuch |
| claude-v1.0.9 | ZIP-Quellen auf Basis von v1.0.8 |
| claude-v1.0.9-fix | Separat geliefertes test109.py |
| claude-v1.0.10 | Zweites ZIP, Hardwaretest offen |
| v1.0.11 | Zusammengeführter Prüfstand, Hosttests, noch ohne Zielbuild |

Die Claude-Importe bilden einen eigenen Entwicklungspfad, der wieder in main zusammenläuft. Die im ZIP enthaltenen QA-Dateien sind historische Beigaben. Der private Gesprächsverlauf ist nicht enthalten. Vor einer öffentlichen Freigabe historische Logs und Rechte prüfen. Es wurde keine eigene Lizenz hinzugefügt.

## Git Bash im entpackten Projekt

Das bestehende GitHub-Projekt ReefSweep hat bereits einen main-Branch. Für die getrennte Prüfstandshistorie zuerst einen eigenen Branch verwenden. Die folgenden Befehle veröffentlichen die gesamte erreichbare Historie samt Messdaten und Tags. Nur ausführen, wenn die Sichtbarkeit des Zielprojekts passt.

```bash
git status
git log --graph --oneline --decorate --all
git remote add origin https://github.com/julian-bauer1/ReefSweep.git
git fetch origin --no-tags
git push --dry-run --atomic origin HEAD:refs/heads/sgbench --tags
git push --atomic origin HEAD:refs/heads/sgbench --tags
```

Bei Konflikten oder bestehenden gleichnamigen Tags abbrechen. Kein Force-Push. Für ein eigenes leeres Repository stattdessen dessen URL und HEAD:refs/heads/main verwenden. Keine erneute Initialisierung mit git init.

## Folgeversion 1.0.12

Im bereits mit origin verbundenen Projekt die Patchdatei aus dem Update mit git apply --check prüfen und mit git apply einspielen. Der Patch enthält keine .git-Dateien und setzt auf dem Quellstand von v1.0.11 auf. Danach git status prüfen. Die vorherigen Angaben zur Ersteinrichtung gelten nur für das erste Einrichten. Es erfolgt kein automatischer Commit, Tag oder Push.

## 1.0.13 für ReefSweep_SG

Der Patch SGbench-1.0.13.patch basiert auf den Dateien von main bei 5f428a6. Im sauberen Repository unter C:/ReefSweep/ReefSweep_SG bei Patchdatei im Elternordner ausführen.

    git apply --check --whitespace=nowarn ../SGbench-1.0.13.patch && git apply --whitespace=nowarn ../SGbench-1.0.13.patch
    git status

Der Patch erhält die unveränderten Messdateien inklusive Zeilenenden. Bei Konflikten keine erzwungene Anwendung. Neben den geänderten Dateien auch neue Skripte, Versuchsnotizen und den Messdatenordner v1.0.12 beim Commit berücksichtigen. Keine automatische Veröffentlichung.

## 1.0.14 für ReefSweep_SG

Der Patch basiert auf main bei 7e3990e. Die 36 geänderten Dateien des letzten Updates wurden mit GitHub abgeglichen. In Git Bash die Patchdatei im Elternordner des bestehenden sauberen Repositorys ablegen und einmal anwenden.

    cd /c/ReefSweep/ReefSweep_SG
    git apply --check --whitespace=nowarn ../SGbench-1.0.14.patch && git apply --whitespace=nowarn ../SGbench-1.0.14.patch
    git status

Nach der Durchsicht separat veröffentlichen. Das folgende Skript führt git add für die Projektdateien dieses Updates, git commit, git tag -a v1.0.14 und git push --atomic origin main refs/tags/v1.0.14 aus. Es prüft vorher Branch, Ziel, Tags, vorgemerkte Änderungen und die Übereinstimmung von HEAD mit origin/main. Testlogs unter logs/ bleiben lokal. Keine automatische Veröffentlichung beim Firmwaretest.

    bash scripts/publish114.sh

Bei einem abgelehnten Push bleiben Commit und Tag lokal. Nach Klärung der Ursache nur den Push wiederholen, falls die Historie weiterhin passt. Keine Tags überschreiben.

## Abschluss 1.0.15

Basis ist main bei b124f3e mit bereits eingespielter Firmware 1.0.15. Nur den Abschluss-Patch im sauberen Repository anwenden. Ein vorhandener Firmware-Tag bleibt erhalten. Der Messdatenstand erhält einen eigenen Tag. Die Befehle zum Veröffentlichen erst nach Prüfung der vorgemerkten Dateien ausführen.

    git apply --check --index --whitespace=nowarn ~/Downloads/SGbench-1.0.15-Messdaten.patch &&
    git apply --index --whitespace=nowarn ~/Downloads/SGbench-1.0.15-Messdaten.patch &&
    python tools/measurements.py >/dev/null && python tools/replay115.py &&
    git diff --cached --stat

    git commit -m "SGbench 1.0.15: Hardwarelauf, Rohdaten und Offline-Auswertung" &&
    git tag -a v1.0.15-messdaten -m "SGbench 1.0.15 mit Messlauf vom 25.12.2026" &&
    git push --atomic origin main refs/tags/v1.0.15-messdaten
