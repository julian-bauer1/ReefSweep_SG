# Git-Historie und Veröffentlichung

Die Tags v1.0.0 bis v1.0.9 sind rekonstruiert. Ein Commit pro vorgefundenem Quellstand enthält jeweils das Prüfstandsprojekt einschließlich vorhandener Binärdateien. Zeitstempel und Importidentität gehören zur Rekonstruktion. Es gibt keine überlieferten Einzelcommits der ursprünglichen Entwicklung. Build-Caches sind ausgeschlossen, lokale Pfade in Prüfprotokollen gekürzt. Die UART-Diagnose 1.0.5-D1 liegt zusätzlich unter diagnostics. Dokumentation und Messdaten sind nach den Versionsständen auf main hinzugefügt.

## Git Bash

ZIP vollständig inklusive .git in einen neuen Ordner entpacken. Keine neue Git-Initialisierung. Im Projektordner prüfen:

    git status
    git log --oneline --decorate
    git tag --list
    git diff v1.0.8 v1.0.9 -- src scripts

Zum Hochladen ein leeres GitHub-Repository anlegen, keine README erzeugen lassen. In der folgenden Adresse DEIN-KONTO durch den eigenen Benutzernamen ersetzen. Vor Veröffentlichung auch historische Messwerte und Lizenzhinweise prüfen. Optional zunächst privat belassen.

    git remote add origin https://github.com/DEIN-KONTO/ReefSweep_SGbench.git
    git push -u origin main
    git push origin --tags

Im Repo ist keine eigene Projektlizenz gewählt. Die MIT-Lizenz der eingebetteten TMCStepper-Bibliothek bleibt im jeweiligen lib-Ordner erhalten. Für künftige Stände Änderungen einzeln committen. Neue Tags erst nach dokumentierten Prüfungen vergeben. Historische Tags nicht umhängen.
