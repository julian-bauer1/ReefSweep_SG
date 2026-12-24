# ReefSweep MINI V5 · SGbench 1.0.9

Versuchsfirmware für den trockenen Nockenprüfstand. D1 mini ESP8266, WANGCL TMC2209 R110 und NEMA11 im Direktantrieb, 3200 Impulse je Umdrehung, mechanisch etwa 329° frei. Kein automatischer Start. Keine Freigabe für eine Pumpe. Der Hardwaretest dieser Version steht aus.

## Start mit Git Bash

Seriellen Monitor schließen. Motorversorgung zum Flashen aus. Rückspeisung zwischen externer 5-V-Versorgung und USB vermeiden. Motorstecker nur spannungsfrei ändern.

    bash scripts/build-flash.sh --port COM5 --no-monitor
    bash scripts/test109.sh --port COM5 --phases AC

Vor jedem w grob mittig ausrichten (etwa ±25°), Hände weg, 12 V bereit. Mechanik fest montieren und Motorversorgung direkt abschaltbar halten. Bei Knacken, unerwartetem Druck oder falscher Bewegung sofort trennen. Strg+C über USB ist kein Not-Aus. USB-Ausfall kann die aktuelle Teilfahrt bis zur Pulsgrenze weiterlaufen lassen.

A bewegt ab Mitte +72°, zur Mitte, −72°, zur Mitte. Sieben Kombinationen aus Geschwindigkeit und Strom. C prüft beide Enden bei 1200 pps und 300 mA Soll. Erst Plus, zweimal um 533 Pulse lösen und erneut anfahren. Dann durchgehend Richtung Minus und dort zweimal wiederholen. Keine Zählabfrage. Das Prüfprogramm endet auf der Minusseite mit deaktiviertem Motor. Nach SG-Fehler keine automatische Weiterfahrt aus unbekannter Lage.

## Mit leichter Reibbremse

Nur bei ausgeschalteter Motorversorgung eine leichte Reibbremse an einer glatten Scheibe befestigen. Kein Festhalten von Hand und keine starre Blockade. Die Bremse darf nicht in die Mechanik geraten.

    bash scripts/test109.sh --port COM5 --phases BD

B entspricht A und D entspricht C. w startet die jeweilige Gruppe, s überspringt einen Fall, q beendet. Nach einem Laststopp in A/B vor dem nächsten Fall neu ausrichten. Bei einem Fehler in C/D endet die Gruppe. UART-, Treiber- oder Protokollfehler beenden die Sitzung. Unter logs entsteht eine ZIP mit serial.txt, samples.csv und summary.csv. Ein CANDIDATE ist eine plausible SG-Folge. Ohne externe Beobachtung bleibt der reale Kontakt unbekannt.

## Schneller Einzelversuch

Erst nach Prüfung von Richtung, Befestigung und Anschlag bei niedrigerer Geschwindigkeit. Ohne Bremse und ohne Pumpe. Für die gewählte Richtung mindestens 300° freien Weg bis zum Anschlag sicherstellen. Bei unklarer Drehrichtung auslassen.

    bash scripts/test109.sh --port COM5 --fast360 plus

Alternativ minus statt plus, vorher neu ausrichten. Eingabe 360 am PC startet genau eine Fahrt. Rampe bis 3200 pps (60 U/min Soll), 300 mA Soll, SGTHRS 42, maximal 3200 Impulse. Ein SG-Stopp beendet die Fahrt auch vor dem erwarteten Kontakt. Bei verfehlter Erkennung kann der Motor bis zum Limit weiterdrücken. Der Grenzwert ist experimentell. Kein Kraftmessgerät, kein Nachweis einer Endlage.

## Entwicklung

Für neue Tests und Auswertung siehe docs/README.md. Hosttests unter Linux mit bash scripts/qa109.sh. Im Betrieb ausschließlich test109.sh nutzen. Ältere Skripte und Module bleiben für Regressionstests im Baum.

## Projektarchiv

[Laborbuch](docs/README.md) · [GitHub und Versionshistorie](docs/Git.md) · [Messdatenindex](measurements/index.csv) · [Hinweise für Analyseagenten](AGENTS.md)
