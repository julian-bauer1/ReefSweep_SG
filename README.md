# ReefSweep MINI V5 · SGbench 1.0.15

Referenzstand für den trockenen Nockenprüfstand mit D1 mini und TMC2209 R110, 3200 STEP-Pulse pro Umdrehung. Am 25.12.2026 endeten alle 362 Abschnitte erfolgreich. Der sporadische Abbruch aus 1.0.14 trat in diesem Lauf nicht auf. Seine Ursache bleibt offen.

- [Messwerte, Beobachtungen und Grenzen](docs/tests/Lauf115.md)
- [Watchdog und beide Versuche mit 1.0.14](docs/tests/Halten115.md)
- [Laborbuch](docs/README.md) und [Git-Anleitung](docs/Git.md)

## Auswertung ohne Motor

Im Projektordner mit Python 3.9 oder neuer ausführen. Für die vollständigen Hosttests werden zusätzlich Bash, GCC und G++ benötigt.

    python tools/measurements.py
    python tools/replay115.py
    bash scripts/qa115.sh

## Optionaler Hardwaretest auf COM5

Nur am befestigten, trockenen Prüfstand mit beiden Anschlägen und ohne Pumpe. Monitor schließen, COM5 überprüfen und bei getrennter Motorversorgung die Nocke auf die Mittelmarkierung stellen. Weg frei halten. Versorgung einschalten und unmittelbar abschaltbar halten. PlatformIO und Python mit pyserial werden benötigt.

    bash scripts/run115.sh --centered

Der Befehl überschreibt die Firmware und beginnt automatisch mit der Bewegung. 50 Zyklen mit aktivem Treiber, danach 30 Neuinitialisierungen mit deaktiviertem Ausgang dazwischen. Während des Versuchs anwesend bleiben. Bei ungewöhnlicher Bewegung, anhaltendem Anschlagdruck oder Erwärmung die Motorversorgung abschalten. Strg+C ersetzt keinen Not-Aus. Nach Abschluss schaltet der Test den Treiber ab. Auch bei Abbruch logs/test115_*.zip aufbewahren. Anschlagkontakt, Geräusch und Endposition separat dokumentieren.
