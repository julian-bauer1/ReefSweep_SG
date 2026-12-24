# ReefSweep MINI V5 · SGbench 1.0.12

Drei einzelne Versuche am trockenen, befestigten 329°-Prüfstand mit D1 mini, TMC2209 R110 und 3200 Impulsen pro Umdrehung. Ziel ist der Vergleich des letzten Anfahrwegs zum Heimanschlag. Keine automatische Wegvermessung, keine Pumpenfreigabe. Der Hosttest verwendet simulierte Pins und Treiberantworten. Zielbuild und Motorversuch stehen aus.

## Start in Git Bash

Vorausgesetzt sind PlatformIO CLI und Python mit pyserial. Seriellen Monitor schließen. Im Ordner mit platformio.ini arbeiten. COM9 bei Bedarf ersetzen. Vor **jedem** Lauf die Motorversorgung trennen, Nocke ohne Gewalt auf die Mittelmarkierung stellen, Hände und lose Teile entfernen und Motorversorgung wieder einschalten. Keine Zusatzlast, keine Fingerbremse. Lauf beaufsichtigen und Versorgung direkt abschaltbar halten. Bei unerwarteter Bewegung oder anhaltendem Druck Motorversorgung trennen. Strg+C ist kein Not-Aus.

**A** baut und flasht die Firmware und startet die Fahrt. Die bisherige Anwendung auf dem D1 mini wird überschrieben.

    bash scripts/run112.sh --port COM9 --mode A --centered --flash

Endlage dokumentieren. Jeder Lauf endet nach der letzten Suche ohne automatischen Rückzug. Für B und C jeweils erneut mittig starten. Sie verwenden die bereits installierte Firmware.

    bash scripts/run112.sh --port COM9 --mode B --centered

    bash scripts/run112.sh --port COM9 --mode C --centered

Die Meldung LATE bedeutet, dass der SG-Stopp außerhalb des Prüffensters lag. Der Prozess liefert dann einen Fehlercode und speichert trotzdem die ZIP. Die Position bleibt unbekannt. Bei fehlendem Kontakt, falscher Richtung oder technischen Fehlern zuerst die Ursache klären. Die drei ZIP-Dateien liegen unter logs/. Bitte je Lauf Kontakt, Luftspalt und Geräusch separat vermerken.

[Versuch und Befunde](docs/tests/Vergleich112.md) · [Laborbuch](docs/README.md) · [Messdaten](docs/Messdaten.md)

## Offline prüfen

    bash scripts/qa112.sh
    bash scripts/build-flash.sh --build-only

Für die Hosttests werden Bash, GCC, G++, Python 3 und die enthaltenen Rohdaten benötigt. Ältere Startskripte gehören zum jeweiligen früheren Firmwaretag.
