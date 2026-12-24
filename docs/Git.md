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
