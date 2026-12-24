# ReefSweep MINI V5 · SGbench 1.0.13

Ein beaufsichtigter Durchlauf vergleicht fünf Rückzugsweiten mit und ohne Haltestrom am Anschlag. Für den trockenen, befestigten 329°-Prüfstand mit D1 mini, TMC2209 R110 und 3200 Impulsen/U. Hostsimulation mit Treiberattrappe geprüft. ESP8266-Zielbuild und Hardwareversuch stehen aus.

## Start mit Git Bash auf COM5

PlatformIO und Python mit pyserial werden benötigt. Monitor schließen. Ohne Pumpe, Wasser, Bremse oder Fingerkontakt testen. Bei getrennter Motorversorgung die Nocke einmal auf die Mittelmarkierung stellen. Anschläge prüfen, Hände und lose Teile vom Antrieb fernhalten. Versorgung einschalten und unmittelbar abschaltbar halten. Im Projektordner mit platformio.ini ausführen.

    bash scripts/run113.sh --centered

Der Befehl baut, überschreibt die Firmware auf COM5 und startet nach dem Flashen alle zehn Fälle ohne Rückfrage. Nicht zwischendurch von Hand zurückstellen. Bei falscher Richtung, anhaltendem Anschlag oder ungewohntem Geräusch Motorversorgung trennen. Strg+C ist kein Not-Aus.

Ein Lauf erzeugt eine ZIP unter logs/test113_*.zip. Auch bei Abbruch diese ZIP aufbewahren. DONE 10/10 bedeutet vollständig gemessen. LATE von +41 bis +96 bleibt sichtbar und beendet diese Diagnose nicht. Am Ende fährt die Nocke 1400 Pulse vom Heimanschlag weg. Endlage und Geräusch separat notieren.

[Messdaten 1.0.12 und Ablauf 1.0.13](docs/tests/Rueckzug113.md) · [Laborbuch](docs/README.md) · [Git](docs/Git.md)

## Offline prüfen

    bash scripts/qa113.sh
    bash scripts/build-flash.sh --build-only

Erforderlich sind Bash, GCC, G++, Python 3 und die enthaltenen Messdaten. Der zweite Befehl benötigt PlatformIO. Historische Startskripte gehören zum passenden Firmwarestand.
