# ReefSweep MINI V5 · StallGuard-Prüfstand 1.0.0

Diese separate Testfirmware für einen Wemos D1 mini (ESP8266) und einen TMC2209 ersetzt beim Hochladen die Anwendung auf dem Board. Dein ReefSweep-Projekt auf dem PC bleibt getrennt. Es gibt keinen WLAN-Zugang, keine App-Steuerung, kein Auto-Home und keinen gespeicherten Nullpunkt. Das Programm nimmt keine Änderungen an den ReefSweep-Einstellungen im EEPROM vor. Eine Sicherung der vorhandenen Firmware und Konfiguration ist trotzdem sinnvoll.

## 1 · In Git Bash flashen

1. ZIP nach C:\GIT_JB entpacken. Im neuen Ordner ReefSweep_SGbench muss platformio.ini liegen. Den bisherigen Ordner ReefSweep nicht überschreiben.
2. Alle Versorgungen abschalten. Für den ersten Upload den D1 mini aus dem Aufbau nehmen und allein per USB-Datenkabel verbinden. Einen offenen Monitor mit Strg+C schließen.
3. In Git Bash den Port prüfen und den Upload für das bestätigte Gerät starten. COM9 ist der zuletzt benutzte Beispielport.

```bash
cd /c/GIT_JB/ReefSweep_SGbench
bash scripts/pio.sh device list
bash scripts/build-flash.sh --port COM9
```

Der letzte Befehl baut, lädt hoch und öffnet den Monitor mit 115200 Baud, LF und lokalem Echo. Beim ersten Build braucht PlatformIO Internet. Der erste Boottext kann unleserlich erscheinen. Danach kommt „ReefSweep MINI V5 / SGbench 1.0.0“ oder nach Eingabe von `help` die Hilfe. Ein nackter D1 kann noch keinen Treiber bestätigen. Die WLAN-LED wird nicht angesteuert.

Falls der Monitor nicht öffnet, nach dem Upload den Port erneut prüfen und separat starten.

```bash
bash scripts/pio.sh device monitor -p COM9 -b 115200 --eol LF --echo
```

Bei „Access denied“ eine zweite Monitorinstanz beenden. Bei „Failed to connect“ USB-Datenkabel, Port und Board prüfen. Den D1 vom Treiber getrennt lassen. Falls die CLI fehlt, zeigt das mitgelieferte pio.sh die Installation für Windows an. Nur kompilieren geht mit `bash scripts/build-flash.sh --build-only`. Das vorgebaute Abbild im Ordner bin dient als Referenz. Das Skript baut aus den Quellen.

## 2 · Vor dem Test mit Motor

USB wieder abziehen. Nur spannungslos verdrahten oder umbauen. Motor sichern, Nabe und Last abnehmen. ENN muss auch beim Booten HIGH bleiben. Externen Pull-up an VIO vorsehen, sofern das konkrete Modul ihn benötigt. Den Treiber nur mit passender Motorversorgung und Logik betreiben. USB-5-V und MP1584-Ausgang nicht parallel verbinden. Für den Monitor am extern versorgten Aufbau den 5-V-Pfad sicher trennen und die Funktion des USB-UART-Adapters prüfen. Alternativ einen separaten 3,3-V-UART-Adapter mit gemeinsamer Masse und ohne Versorgungspin verwenden. Keine zwei TX-Ausgänge zusammenschalten.

| D1 mini | GPIO | TMC2209 |
| --- | --- | --- |
| D5 | 14 | STEP |
| D6 | 12 | DIR |
| D7 | 13 | ENN, aktiv LOW |
| D1 | 5 | RX direkt an PDN_UART |
| D2 | 4 | TX über insgesamt ca. 1 kΩ an denselben PDN_UART |
| 3V3 | – | VIO |
| G | – | gemeinsame Masse |

Motorversorgung VM direkt an 12 V. Den MP1584 vor dem Anschluss des D1 auf 5,0 V einstellen und messen. Die funktionierende UART-Schaltung beibehalten, einen vorhandenen Serienwiderstand nicht doppeln. Das WANGCL-Pinbild muss am tatsächlichen Modul geprüft werden. Voreinstellungen unter src/board/board_profile.h sind UART-Adresse 0, 19200 Baud, R_SENSE 0,11 Ω und ein Sollwert von 300 mA RMS. Vor dem Test mit beiden Shunts und dem Motor abgleichen. Nach Änderungen den Quellstand neu bauen.

## 3 · Erstkontakt

Nach jeder Eingabe auf READY warten. Befehle einzeln mit Enter senden. Kein mehrzeiliges Einfügen.

1. `check` prüft IOIN, ENN/STEP, Schreibzähler, Mikroschritte und Treiberstatus bei deaktiviertem Ausgang. Erst bei „UART OK. Outputs disabled.“ fortfahren. Bei einem Fehler die komplette Zeile mit stage, IOIN, DRV_STATUS und GSTAT aufheben. IOIN deutet auf Versorgung, Adresse oder UART, ENN/STEP auf einen unerwarteten Pinpegel. Ein fehlgeschlagener Test sperrt die Bewegung.
2. Ohne Nocke bei freier Welle `free 40 400 5` senden. Das entspricht bei 1,8° und 1/16-Mikroschritten etwa 4,5°. Bei diesem kurzen Test ist next_seek=blocked normal. Danach kann `free -40 400 5` die Gegenrichtung prüfen.
3. Erst bei einwandfreiem Lauf und genügend Freiraum `free 240 800 5` einzeln testen. Das entspricht 27°. Die Schwelle 5 ist ein Testwert. Die CSV-Zeilen enthalten Zeit in µs, Impulszähler vor und nach der UART-Abfrage und den StallGuard-Wert. Bei Unsicherheit die Messreihe auswerten, bevor die Nocke angebaut wird.

## 4 · Begrenzte Suche

Syntax für beide Fahrarten ist `free|seek <signierte Impulse> <Zielimpulse/s> <Schwelle>`. Erlaubt sind 1 bis 800 Impulse pro Befehl in jeder Richtung, 400, 800, 1200 oder 1600 Impulse/s und Schwellen von 1 bis 255. 2400 und 3200 sind nur für freie Fahrt ohne Nocke vorgesehen. Der Start erfolgt mit 400 Impulsen/s, alle 16 Impulse steigt der Zielwert um 200. Die ersten 16 Impulse liefern keine ausgewertete Probe.

Nur nach einer sauberen Freifahrt und mindestens drei um je einen Vollschritt getrennten Messungen im konstanten Bereich erscheint next_seek=allowed-once. Genau eine Suche mit gleicher Richtung, Frequenz und Schwelle ist dann möglich. Den ersten Test im freien Raum durchführen. Zum Beispiel entsprechen `seek 160 800 5` insgesamt 18° Weg. Diese Zahl setzt einen vorher kontrollierten Freiraum voraus. Bei montierter Nocke nur aus ausgemessener Ausgangsstellung, mit beendeter Rampe vor dem Kontakt und minimalem Überweg testen. Keine automatische Rückfahrt. Keine Freigabe für eine volle Referenzfahrt. Nie mit der Hand abbremsen.

| Meldung | Bedeutung |
| --- | --- |
| PULSE_LIMIT | Vorgegebene Zahl der STEP-Flanken erreicht. Kein Nachweis der mechanischen Position. |
| SG_LOW | Ein ausgewerteter Messwert liegt bei oder unter dem Doppelten der Schwelle. Kontakt prüfen. |
| LOW_IN_RAMP | Früher niedriger Wert bei der Suche. Kein gültiger Anschlag. |
| ZERO_OR_INVALID | Null oder unplausibler Wert. Keine Position übernehmen. |
| ABORT | Eingabe erkannt. Bei gepufferten Zeichen ist ein neues check nötig. |
| TIME_LIMIT, BUFFER_LIMIT | Messung abgebrochen, Aufbau und Diagnose prüfen. |
| CONFIG_FAULT, DRIVER_OR_UART_FAULT | Treiber oder Bus prüfen, danach check wiederholen. |

Die Zeitgrenze wird in der Hauptschleife und im Timer geprüft. Beim Empfang eines Zeichens bricht die Hauptschleife nach Rückkehr aus dem laufenden UART-Zugriff ab. Das ist kein Hardware-Not-Aus. Der Motor wird am Ende stromlos. Es gibt keine Überwachung des Gesamtwegs über mehrere Befehle oder einer tatsächlichen Wellenposition. Nur für trockene Prüfstandsversuche.

## Zurück zu ReefSweep

Den Port schließen, sämtliche Versorgungen trennen und den D1 wieder separat per USB verbinden. Für deinen vorherigen Stand mit dem richtigen lokalen Projekt und dem bestätigten Port arbeiten. Die alte Konfiguration kann Auto-Home auslösen. Vor dem erneuten Zusammensetzen Nabe abnehmen und Einstellungen kontrollieren.

```bash
cd /c/GIT_JB/ReefSweep
bash scripts/pio.sh run -e d1_mini_stepper -t upload --upload-port COM9
```

## Aufbau und Prüfumfang

Die Ordner entsprechen dem ReefSweep-Aufbau. lib/reef_core und lib/reef_app enthalten Ablauf und Grenzwerte in C. lib/reef_hal enthält die Schnittstelle, src/platform den Timer und die TMC-Anbindung in C++. Die D1-Konfiguration verwendet espressif8266 4.2.1 und TMCStepper 0.7.3. Das Ziel mini_v5_bench aus dem Druckpaket ist als Alias vorhanden. Native Logiktests laufen mit `bash scripts/host-tests.sh` und GCC. Der Zielbuild und eine Simulation mit der Treiberbibliothek wurden geprüft. Ein realer Upload, das UART-Timing am Modul und mechanische Anschlagtests stehen aus.
