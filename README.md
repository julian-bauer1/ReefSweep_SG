# ReefSweep MINI V5 · SGbench 1.0.7

Versuchsfirmware für den bisherigen trockenen Prüfstand mit Nocke und Anschlag. Keine Produktionsfirmware. Nur unter Aufsicht und mit direkt erreichbarer Abschaltung der Motorversorgung. Keine laufende Pumpe. Nicht in die bewegte Mechanik greifen. Motorstecker nur spannungsfrei ändern.

## Git Bash

In einen eigenen Ordner entpacken und im Ordner mit platformio.ini arbeiten. Seriellen Monitor schließen. D1 mini und Treiber wie bei 1.0.6. D5 STEP, D6 DIR, D7 ENN, D1 RX, D2 TX über 1 kΩ. R110, 300 mA Soll, 16 Mikroschritte, 3200 Impulse je Umdrehung ohne Getriebe.

    bash scripts/build-flash.sh --port COM5 --no-monitor

Vor jedem Start Mechanik freigängig, fest montiert, 12 V angeschlossen. Zum ersten Test Nocke ungefähr mittig, frei in Minusrichtung. Kein Winkel einzugeben. Die Beschleunigungsphase blendet SG aus. Direkt am Anschlag kann bereits Druck entstehen. Der Aufruf startet nach UART-Prüfung ohne START. Nach Boot allein keine Bewegung.

    bash scripts/cal107.sh --port COM5 --blocks 0

Erst wenn BENCH_DONE, dreifacher Kontakt und Mitte optisch plausibel sind, Mittellage markieren. Zum Vergleich vor dem Freigeben des Motors beobachten. Dann einzeln starten und jeweils prüfen.

    bash scripts/cal107.sh --port COM5 --blocks 2
    bash scripts/cal107.sh --port COM5 --blocks 10

Jeder Aufruf beginnt mit einer neuen Erstkalibrierung. 0 bis 30 Blöcke erlaubt. Zuerst ohne Last, dann mit reproduzierbarer leichter Prüflast kurz wiederholen. Keine Hand als Last. Bei Rattern, anhaltendem Druck, fehlerhafter Bewegung oder starker Erwärmung Motorversorgung sofort abschalten. Strg+C fordert Abbruch über USB an, keine garantierte Sofortabschaltung. Bei Verbindungsverlust kann die laufende Fahrt bis zum Limit weiterlaufen. Ohne ACK keine nächste Fahrt. Nach Fehler Ursache klären und neu starten.

## Ablauf und Grenzen

* INIT sucht negativ mit 800 pps, maximal 3200 Pulse. TRAIN und VALID fahren bei 1200 pps mit reduziertem Haltestrom zwischen den Fahrten. Drei Durchquerungen pro Richtung zum Lernen und drei pro Richtung zur Kontrolle. Die erste Position ist frei, der zulässige Gesamtweg ist spezifisch für diesen Prüfstand (2800 bis unter 3040 Impulse). Das ist kein universeller Winkelmesser.
* Auf negativen vollständigen Querfahrten ab 2800 Pulsen wird die Softwaregrenze auf SG ≤ 28 gesetzt, wenn mindestens 50 gewertete Beobachtungen vorliegen und das bisherige Minimum mindestens 36 ist. Sonst bleibt die normale Schwelle. active=1 zeigt die Aktivierung. Diese Hypothese wurde an denselben Messdaten entwickelt und überprüft.
* TOUCH sucht positiv aus der geschätzten Position, Limit erwarteter Weg plus 80. RELEASE fährt 533 Impulse zurück, dann erneut TOUCH. Drei aufeinanderfolgende Treffer innerhalb ±40 Impulsen (4,5°) sind gefordert. Bei 41 bis 72 Impulsen Abweichung wird die Trefferfolge zurückgesetzt. Maximal sechs Anfahrten insgesamt je Gruppe. Größere Abweichung, fehlender Kontakt, SG-Stopp auf freier Strecke, UART- oder Treiberfehler beenden die Sitzung. Keine automatische Wiederholung bei unbekannter Position.
* CENTER fährt rechnerisch in die Mitte. SWEEP wiederholt −45°, +60°, −90°, +45°, −60°, +90° gerundet. Nach jeweils 6 bis 12 Zielen pseudozufällig erneute positive Dreifachreferenz und Rückkehr zur Mitte. Sie korrigiert den Bezug, lernt die Schwellen nicht neu. Am Ende Ausgänge aus. Keine Speicherung auf dem ESP.
* PULSE_LIMIT ist bei fixed=1 das vorgesehene Ende einer Positionsfahrt, bei der Anschlagsuche ein Fehler. pos_est und err sind Impulse, positive err bedeutet spätere Detektion. Während INIT/TRAIN/VALID ist pos_est noch kein gültiger Winkel. Die Toleranz ist eine Prüfgrenze, keine zugesicherte Genauigkeit. SG ist ein Lastsignal. Auch drei Treffer beweisen die Position nicht.
* logs enthält TXT und CSV, bei Erfolg zusätzlich JSON. Bei Fehler auch unvollständige Logs aufheben und Zeitpunkt sowie Beobachtung notieren. Für den nächsten Vergleich je Lastfall getrennte Ordner verwenden. Alte cal106-Skripte nur für Regressionstests.

## Integration

src/reef_cycle.h kapselt Zustandsfolge, Winkelziele, Kontaktprüfung und Wiederholung. src/calibration.h übernimmt das richtungsgetrennte Lernen. next(), fixed() und guard() vor jeder Fahrt auslesen, record() ausschließlich nach geprüftem Hardwareergebnis aufrufen. Bei Fehler Instanz verwerfen und Motor deaktivieren. src/main.cpp ist der blockierende Prüfstand-Adapter mit PC-Quittierung. Für die spätere Produktintegration sind nichtblockierender Ablauf, Fehlerverriegelung, Erprobung unter realer Last und unabhängige Positionskontrolle offen.

## Prüfung

bash scripts/qa107.sh startet Hosttests mit gcc, g++ und python3. python3 scripts/guard107.py PFAD_ZU_DEN_106_CSV prüft nur die erste Schwellwertunterschreitung der negativen 1200-pps-Querfahrten. QA enthält Protokolle. Timer, Haltestromübergang am Pulsziel und reale Kontaktposition müssen auf Hardware überprüft werden.
