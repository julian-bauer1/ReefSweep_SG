ReefSweep UART 1.0.5-D1 / Diagnose, keine Kalibrierung
Separat entpacken, nicht über SGbench kopieren. TMCStepper 0.7.3 lokal mit MIT-Lizenz.
Änderung in src/source/TMC2208Stepper.cpp der Bibliothek: vollständige Antwort, Header
und Prüfsumme über reef_uart.h prüfen. CRC 00 zulassen, Timeout 0 bleibt ungültig.
Der Test bleibt bei 19200 Baud, Adresse 0, RX D1/TX D2 über 1 kOhm, ENN D7, STEP D5.
Firmware hält ENN hoch, sendet keine Schritte. Nur SGTHRS wird flüchtig auf 5 geschrieben.
Kein Betrieb der Pumpe. Trocken prüfen. Keinen Stecker unter Spannung ändern.
12 V zum Flashen aus. USB und externe 5 V gegen Rückspeisung trennen.
In Git Bash im Projektordner:
bash scripts/build-flash.sh --port COM5 --no-monitor
TMC wie bisher versorgen. Monitor:
bash scripts/pio.sh device monitor -p COM5 -b 115200 --eol LF --echo
uart
Bei READY zweimal wiederholen ohne Reset. Strg+C schließt Monitor.
PASS: zwei Zählerumläufe ohne Fehler. RETRY: wiederholte Übertragung nötig.
FAIL: abbrechen, vollständigen Text mit START, FAIL und RESULT sichern.
Das ist ein Test im Stillstand. Motorbetrieb und EMV unter Last bleiben zu prüfen.
Zum Zurückwechseln bisheriges Projekt erneut flashen. Das enthält noch die alte Bibliothek.
