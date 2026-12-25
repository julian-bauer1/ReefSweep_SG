# ReefSweep MINI V5 · SGbench 1.0.14

## 1.0.15

`bash scripts/run115.sh --centered` (COM5, Nocke auf Mittelmarke). Baut, flasht und testet ohne weitere Eingabe, ca. 15 Minuten. Der Motor bleibt in den 50 Zyklen bestromt. Hosttests: `bash scripts/qa115.sh`. Details: [docs/tests/Halten115.md](docs/tests/Halten115.md).


Beide Anschläge mit dauerhaft aktivem Treiber im Testlauf. Zehn Hin- und Rückfahrten, vier Zwischenpositionen, eine Kontrollrunde und eine berechnete Mittelanfahrt. COM5, D1 mini, TMC2209 R110 und 3200 Impulse je Umdrehung. Nur für den trockenen, befestigten Prüfstand mit ungefähr 329° freiem Weg und beiden mechanischen Anschlägen. Die Hostsimulation ist geprüft. Der ESP8266-Build und der Hardwarelauf stehen aus.

## Start mit Git Bash

PlatformIO und Python mit pyserial werden benötigt. Monitor schließen und COM5 prüfen. Motorversorgung trennen, Nocke einmal auf die Mittelmarkierung stellen und den Weg in beide Richtungen freihalten. Ohne Pumpe, Wasser oder Zusatzlast arbeiten. Hände und lose Teile fernhalten. Versorgung einschalten und unmittelbar abschaltbar halten. Im Ordner mit platformio.ini ausführen.

    bash scripts/run114.sh --centered

Der Befehl baut, überschreibt die Firmware auf COM5 und startet selbstständig alle Fahrten. Während des Versuchs bleibt der Motor auch in den Messpausen aktiv. Bei ungewohnter Bewegung, dauerhaftem Druck gegen einen Anschlag oder Erwärmung die Motorversorgung trennen. Strg+C ersetzt keinen Not-Aus. Der Test deaktiviert den Treiber nach der Mittelanfahrt oder bei Abbruch.

Die ZIP unter logs/test114_*.zip auch nach Abbruch aufbewahren. Anschlagkontakt links und rechts und sichtbare Endposition separat dokumentieren.

[Messdaten 1.0.13 und Versuchsplan 1.0.14](docs/tests/Beide114.md) · [Laborbuch](docs/README.md) · [GitHub](docs/Git.md)

## Prüfung ohne Motor

    bash scripts/qa114.sh
    bash scripts/build-flash.sh --build-only

Für die Hosttests werden Bash, GCC, G++, Python 3 und die enthaltenen Messdaten benötigt. Der Zielbuild benötigt PlatformIO. Historische Skripte und Firmware gehören zum jeweiligen früheren Stand.
