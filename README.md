# ReefSweep MINI · SGbench 1.0.5

Beaufsichtigter trockener Prüfstand ohne Pumpe. Entwicklungsstand, kein autonomes
Homing im Aquarium. Wemos D1 mini, TMC2209 Adresse 0, R110, D5 STEP, D6 DIR,
D7 ENN, RX D1, TX D2 über 1 kΩ, 19200 Baud. Direktantrieb, 3200 Pulse/U.
Keine automatische Bewegung beim Einschalten. Die D1-Diagnose wird ersetzt.
TMCStepper 0.7.3 mit der in UART 1.0.5-D1 geprüften Änderung ist in lib enthalten.
Keine zweite Kopie installieren. Windows Git Bash wie bisher. Neues Verzeichnis
verwenden, keinesfalls in den UART-Testordner oder über den alten Build entpacken.

## Flash und Test

Seriellen Monitor schließen. Motorversorgung zum Flashen aus, Rückspeisung zwischen
USB und externer 5-V-Versorgung vermeiden. Nie Stecker unter Spannung ändern.
Im Projektordner mit platformio.ini ausführen.

    bash scripts/build-flash.sh --port COM5 --no-monitor

Nocke stromlos frei zwischen den Anschlägen platzieren. Kein Winkel einzugeben.
Mechanik sichern, Hände weg, unabhängige Abschaltung in Reichweite, USB zum
Protokollieren, TMC wieder mit 12 V versorgen. Keine zweite serielle Anwendung.

    bash scripts/cal105.sh --port COM5 --quick

START autorisiert 13 bis 15 Fahrten bei 800 pps. Nur bei BENCH_CANDIDATE und
plausiblen sichtbaren Kontakten anschließend stromlos wieder frei platzieren
und für den Vergleich nach Einschalten folgenden Befehl ausführen.

    bash scripts/cal105.sh --port COM5

START autorisiert 43 bis 55 Fahrten. Erster Lauf in Richtung Minus. Bei anhaltendem
Druck, Knacken oder unerwartetem Verhalten sofort Motorversorgung trennen.
Strg+C versucht einen Abbruch, keine garantierte Notabschaltung. Bei Fehler nicht
blind neu starten. Den gesamten Ordner logs mit Sichtbeobachtungen sichern.

## Was wird gemessen?

Erste Suche aus unbekannter freier Position, ohne Übernahme als Gesamtweg.
Anlauf ab 400 pps. Die SG-Auswertung beginnt bei 800/1200/1600 pps ab 48/80/112
Pulsen plus UART-Latenz. Start direkt am Anschlag bleibt ungetestet. Wird ein
Kontakt verfehlt, kann der Antrieb bis zum Pulslimit weiterdrücken. Maximal 3200
Pulse pro Suchfahrt. Die 300°-Untergrenze ab der ersten Querfahrt ist eine grobe
Plausibilitätsgrenze der MINI-Mechanik. Ein SG-Ereignis ist kein Positionsnachweis.

Volltest: je 3 Paare bei 800, 1200, 1600 pps, jeweils mit und ohne gehaltene Pause.
hold=1 bedeutet Start aus aktiver Haltephase, hold=0 aus deaktiviertem Zustand.
Nach einem SG-Ereignis immer zunächst kurze Absenkung auf Stromstufe 3 und Prüfung
nach 160 ms. Für die Pause ohne Halten wird danach ENN abgeschaltet. Mit Halten
begrenzt Timer1 die Zeit auf ca. 3 s. PC quittiert jeden Lauf automatisch.
300 mA Soll, Stromstufe 8 während der Fahrt. Keine Strommessung.

Anfangsschwellen bei 800 pps positiv 7, negativ 5, bei 1200 pps 10 und bei
1600 pps 15. Sofortiger Stopp im Messbereich bei SG_RESULT <= 2 × SGTHRS.
Für die statistische Auswertung bleiben die letzten 96 Pulse vor dem Ereignis
außen vor. Getrennte SG-Stichproben mit mindestens einem Vollschritt Abstand
ab Ende der letzten Antwort. Pro Richtung schlechtestes 5. Perzentil und höchster
Auslösewert. Schwelle = abgerundete Summe geteilt durch vier, höchstens 24.
Mindestens 8 SG Abstand, Freilaufreserve mindestens 4 im 5. Perzentil. Ein einzelner
tiefer Wert oberhalb der Sofortabschaltung verwirft so nicht die komplette Serie.

Bei Wegstreuung über 72 bis höchstens 120 Pulse maximal ein zusätzliches Paar
pro Profil. Dann engste Dreiergruppe für den Weg, alle Lastdaten bleiben erhalten.
Bei größerer Streuung, Richtungsdifferenz über 108 Pulsen, früher Blockade,
Pulslimit, UART-Wiederholung oder Treiberfehler Abbruch. Die Profilbewertung
gewichtet die geringere relative SG-Reserve beider Seiten und die Wegstreuung.
Die sechs Kontrollfahrten prüfen den besten Parametersatz bei maximal 72 Pulsen
Abweichung je Richtung, Weglimit Median plus 100 Pulse, höchstens 3200.
Grenzen experimentell. Die Auslösewerte sind durch die Suchschwelle beeinflusst.

## Ergebnisse

logs/cal105_*.txt enthält die UART-Zähler je Fahrt (timeout, bad, zero = gültige
CRC 00), Treiberstatus und ggf. CUTOFF als reine Diagnose. CSV enthält Messreihen
auch bei fehlender SG-Auslösung, sofern die USB-Übertragung erhalten bleibt.
FAIL benennt den Abbruchgrund. BENCH_CANDIDATE erzeugt JSON auf dem PC mit
neg/pos in Pulsen (×0,1125 für Sollgrad), SGTHRS, Geschwindigkeit und Haltemodus.
Keine ungeprüfte Übernahme beim Neustart, keine EEPROM-Schreibvorgänge.
Die älteren auto-stallguard-Skripte sind nur für alte Diagnoseprofile.

## Nachprüfung

bash scripts/qa105.sh (gcc, g++, Python 3). Mit alten Logs anschließend
python3 scripts/replay105.py /pfad/zum/logordner
QA/replay.txt enthält 15 vollständige Einzelmessungen aus fünf älteren Serien und
12 aus 1.0.4. Die 97 alten probe-Ausgänge enthalten die ersten 15 bereits.
Alte Anfahrt, Geschwindigkeiten und Schwellen stammen aus den jeweiligen Logs.
Das Replay beurteilt vorhandene Messwerte, simuliert keine neue Motordynamik.
Es enthält keine vollständige 1.0.5-Serie und keine erfundenen Daten für Fehlfahrten.
QA/native-tests.txt enthält zusätzlich synthetische Tests des Auswahlverfahrens,
der CRC-Prüfung, der Fahrgrenzen und des seriellen Dialogs.
