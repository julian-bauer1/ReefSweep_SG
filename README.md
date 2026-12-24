# ReefSweep MINI V5 · StallGuard-Prüfstand 1.0.3

## Schnellstart für 1.0.3

Neues Verzeichnis verwenden. Nur beaufsichtigter, trockener Prüfstand ohne Pumpe.
Vor dem Flashen Motorversorgung trennen, keine Steckverbindungen unter Spannung ändern.
Verdrahtung und R110 prüfen. USB und Step-down dürfen nicht unkontrolliert rückspeisen.
Der Wicklungswiderstand 8,2 statt 4,8 Ohm ist ungeklärt. Strom bleibt bei 300 mA Soll.

    bash scripts/build-flash.sh --port COM5 --no-monitor

Nocke bei ausgeschaltetem Antrieb mittig positionieren. Nur für ca. 340° freien Weg
zwischen den Anschlägen. 180° bis zum ersten Anschlag in Richtung Minus angenommen
(165–195° zulässig). Bei abweichendem Abstand --start-deg anpassen.
Mechanik sichern, Hände weg, unabhängige Abschaltung griffbereit. Versorgung einschalten.
Seriellen Monitor schließen. Git Bash im Projektordner verwenden.

    bash scripts/auto-stallguard.sh --port COM5 --profile calibrate --span-deg 340 --start-deg 180 --direction - --speed 800

START gibt die ganze Reihe frei. Nach Start keine CONTACT-Abfrage im Profil calibrate.
Bei unerwarteter Bewegung, Knacken oder Druck sofort Versorgung abschalten.
Strg+C versucht einen Abbruch, ist kein garantierter Not-Aus. Nach Abbruch vor Neustart
stromlos neu ausrichten. Niemals einen verfehlten Kontakt durch mehr Weg erzwingen.

Erste Suche mit 1600 pps, dann je drei vollständige Fahrten pro Richtung mit 800 pps
und sechs Kontrollfahrten. Wenn alle Kontakte sichtbar plausibel sind, neu zentrieren
und denselben Befehl ohne --speed 800 für den Vergleich 800/1200/1600 ausführen.
Maximal 25 Fahrten bei Standardwerten. Kein automatischer Start nach Reset.

## Auswertung

Der ESP stoppt lokal beim ersten gültigen RUN-Wert bis einschließlich 2 × SGTHRS.
Der Anlauf bis zur Messfreigabe (48/80/112 Pulse, plus Lesezeit) muss frei sein.
Auch bei 0 wird sofort gestoppt. Das Skript prüft danach Richtung, Status, Einstellungen,
Vollständigkeit und Wegfenster (340 ±12°). Kein Weiterfahren bei unklarer Position.
Alle Winkel sind kommandierte Pulse / 3200 × 360°, keine gemessenen Winkel.

Trainingsschwellen 5/9/15. Normallast bis 5° vor dem frühesten erwarteten Kontakt.
Für Perzentile mindestens acht zeitlich über den Weg getrennte Messungen.
Je Richtung kleinster Fahrtwert minus höchster Auslösewert mindestens 8 SG-Einheiten,
sonst Geschwindigkeit auslassen. Maximal 6° Gesamtstreuung pro Geschwindigkeit.
SGTHRS = abgerundete Summe beider Grenzwerte geteilt durch vier. Gewählt wird die
größte Reserve der schwächeren Richtung. Die sechs neuen Fahrten müssen innerhalb
±4° des Trainingsmedians liegen, mit mindestens vier SG-Einheiten Freiraum.
Grenzen experimentell. Der letzte Wert ist durch die Suchschwelle beeinflusst.
Eine Blockade im passenden Fenster kann wie ein Anschlag aussehen.

logs enthält Rohprotokoll, samples.csv und nur bei Erfolg candidate.json.
Letzteres enthält beide Schwellen, Fahrprofile und geschätzten Weg. Keine dauerhafte
Übernahme in den ESP. Automatik läuft auf dem PC. Keine Freigabe für Aquarienbetrieb.
QA/replay.txt zeigt Einzelprüfung der 16 alten probe-Befehle vom 23.12. 21:52,
ohne neue Echo-Felder. Kurze Profile können zu wenig unabhängige Werte enthalten.
Die folgenden Kapitel beschreiben die bisherigen Diagnoseprofile.
Separate Prüfstandsfirmware für Wemos D1 mini ESP8266, WANGCL TMC2209, NEMA11.
Gleiche Projektstruktur / Pinbelegung wie 1.0.0, kein WLAN, keine App,
kein Auto-Home, kein EEPROM. Automatische Testserie nur nach explizitem START am PC. **Nur trockener,
beaufsichtigter Prüfstand.** Geänderte Firmware noch nicht am echten Motor
validiert. Ziel ist eine kontrollierte, wiederholbare Anschlagabschaltung.

## Diagnose-Update 1.0.2 nach vier Gegenrichtungs-Logs

- GSTAT.reset vor Konfiguration explizit löschen (nur wenn keine anderen
  Fehlerbits gesetzt sind), Schreibbestätigung/Readback prüfen und danach
  jeden neuen Reset während Konfiguration oder am Fahrtende als Fehler behandeln.
  Eine TMCStepper-Eigenheit: GSTAT(uint8_t) schreibt immer 0b111.
- Tatsächlichen DIR-Pegel (IOIN Bit 9), ENN und STEP vor Motorfreigabe
  auslesen und prüfen. start_IOIN/start_DIR im Log.
- UART-Antwort, die über die Wegabschaltung hinaus eintrifft, separat als
  terminal_sample protokollieren (diagnostic_only=1); sie bleibt ausdrücklich
  kein SG-Erfolg und darf keine weitere Bewegung auslösen.
- Keine Änderung von Strom, Rampen, SG-Schwellen, 5 ms Enable-Verzögerung
  oder Weg- und Zeitgrenzen; keine zusätzliche Haltekraft. Das macht die
  Diagnose mit bisherigen Logs vergleichbar.
- Fixes kompiliert und Logik simuliert; tatsächliche TMC-Registertransaktionen
  und Mechanik nur am realen Prüfstand verifizierbar. Der Treiber-Reset und
  die DIR-Fehlermeldungen sind neue Abbruchbedingungen, keine bestätigte
  Ursache der beobachteten Fehler.

### Aktueller Fokus-Test (beide Richtungen je 5 × 800 pps)
Skript erwartet jetzt Firmware 1.0.3:
```bash
bash scripts/build-flash.sh --port COM5 --no-monitor
bash scripts/auto-stallguard.sh --port COM5 --span-deg 340 --start-deg 180 --direction=- --profile focus --repeats 5 --overrun-deg 10
```
Startwinkel tatsächlich messen und ggf. anpassen, Nocke stromlos setzen.
Bei SG_ZERO am Referenzkontakt nur CONTACT eingeben, wenn sichtbar berührt.
Bei verfrühtem Stopp keinen automatischen Grenzwert erweitern.
Bei mechanischem Druck ohne unmittelbare Abschaltung Versorgung aus.
Bei erneutem UART-Fehler Verdrahtung/VM prüfen; kein automatischer Retry.
Der Focus-Modus testet 800 pps, lange Referenz und Freifahrt 1600 pps.
Andere Profile weiterhin verfügbar. Die alte 1.0.0/1.0.1 Logikentwicklung
unten dient der Dokumentation.

## 1 · Flashen (Windows / Git Bash)

Vorhandenen Projektordner ReefSweep_SGbench als _1.0.0 sichern oder neuen
ZIP-Inhalt separat ablegen. ZIP vollständig entpacken; platformio.ini muss
direkt im Verzeichnis ReefSweep_SGbench liegen. Hauptprojekt ReefSweep
nicht überschreiben. Wemos alleine über USB anschließen, keine 12 V,
kein TMC, keine zweite 5-V-Quelle. Vorherigen Monitor mit Strg+C schließen.

```bash
cd /c/GIT_JB/ReefSweep_SGbench
bash scripts/pio.sh device list
bash scripts/build-flash.sh --port COM5
```

COM5 war zuletzt erfolgreich; bei Änderung den erkannten Port einsetzen.
Der Build ersetzt beim Upload die laufende App, nicht die PC-Quellen.
Nach dem Upload öffnet das Skript den Monitor. Manuell:
```bash
bash scripts/pio.sh device monitor -p COM5 -b 115200 --eol LF --echo
```
Erwartet: SGbench 1.0.3, READY. Falls erste Zeile unleserlich/ungültig,
auf READY warten, help einzeln von Hand eingeben. Keine Befehlsblöcke
auf einmal einfügen. CH340 bei erneutem Portfehler: funktionierenden
Treiber (3.7.2022.1, sofern der bei dir geholfen hat) im Geräte-Manager
kontrollieren.

## 2 · Aufbau (unverändert, spannungslos umstecken)

| D1 mini | GPIO | TMC2209 |
| --- | --- | --- |
| D5 | 14 | STEP |
| D6 | 12 | DIR |
| D7 | 13 | ENN, aktiv LOW |
| D1 | 5 | RX direkt PDN_UART |
| D2 | 4 | TX über insgesamt 1 kΩ an PDN_UART |
| 3V3 | – | VIO |
| G | – | gemeinsame Masse |

VM 12 V, Elko 100 uF / 35 V nahe VM/GND, ENN Pull-up an VIO.
Zum USB-Debuggen MP1584 OUT+ zum Wemos physisch trennen/isolieren;
USB-5V und MP-Ausgang nie parallelschalten. Steckmodule/Motor nicht
unter Spannung stecken. Mechanische Nocke sichern; Hände fernhalten.
Not-Aus/Versorgungsabschaltung zugänglich halten; UART-Abbruch ist kein
Hardware-Not-Aus. Strom-/Temperaturmessung, tatsächliche Motor-/Rsense-
Spezifikation prüfen; bisheriger Motorwiderstand 8,2 statt 4,8 Ohm
ungelöst. Deshalb kein höherer Motorstrom als bisher 300 mA Soll-RMS.

## 3 · Was ist neu?

- Rampenphase START und konstante Fahrt RUN explizit getrennt.
- CRC-geprüfte plausible SG-Null-/Niedrigwerte während des BEGRENZTEN
  Anlaufs werden protokolliert, aber nicht mehr als Stall gewertet.
  UART-Fehler, ungültige SG-Werte (ungerade/>510), Abort, Weg- und
  Zeitgrenze bleiben wirksam. In RUN stoppt SG=0 sofort als SG_ZERO,
  auch bei confirm=2; mechanischen Kontakt separat bestätigen.
- Die Startzone ist nur zulässig, wenn der Weg mechanisch sicher frei ist.
  Bei 1600 pps / ramp=200 sind es 112 STEP-Flanken (12,6 Grad)
  plus UART-Abtastlatenz; für Anschlagtest mindestens 20 Grad Abstand.
- SG_LOW bei SG_RESULT <= 2 * SGTHRS nach Startzone. confirm 1 ist
  Default und minimiert den Weg gegen Anschlag; confirm 2 braucht zwei
  niedrige Werte, deren Abfragen mindestens einen vollen Schritt
  NACH der vorigen Antwort auseinander liegen; hoher Wert setzt zurück.
- Seek einmalig nach freier Fahrt mit identischer Richtung, Geschwindigkeit,
  Schwelle und unveränderter Konfiguration. Mindestens 3 unabhängige
  RUN-Stichproben und SG-Minimum >= 2*Schwelle + 8. Neue check-/settings-
  Änderung verbraucht alte Freigabe. Kein zweiter seek ohne neue Freifahrt.
- Free max 800 Impulse; seek nun max 240 Impulse / 27 Grad, mindestens
  Rampenweg plus 32 Impulse. Beide mit ISR-Hardlimit und Timeout <=2,05 s.
- Sofort ENN deaktivieren bei Fahrtende, vor Ausgaben und nach Fehler.
  Kein Haltestrom implementiert: am Anschlag kein weiteres Drücken.
- Laufzeitparameter ohne EEPROM: current 200..300 (25 mA Schritte,
  Sollwert, tatsächlicher Strom abhängig von Rsense und Treiberquantisierung),
  ramp 100/200/300/400 (pps Zunahme pro Vollschritt), confirm 1/2.
  Änderungen erfordern neues check; Reset setzt 300/200/1.
- Log ergänzt: gate, startup_zero, baseline_min, first_low_step/us,
  decision_step/us, disabled_us, extra_after_decision, START/RUN-Phase.
  Zeit ab Beginn der Messschleife nach Start, NICHT physische Kontaktzeit.
  Angezeigte Abschaltzeit ist Software-Zeit nach ENN-Deaktivierung,
  bei normalem Pulsende eine obere Schranke, keine Oszilloskopmessung.
  UART-Werte mit 8-9 ms Latenz bei altem realen Log; nach Maximalweg
  eingetroffene Antworten sind keine gültige Anschlagmessung.

## 4 · Anschlagtest vor PCB-Bestellung

Stets einzelnen Befehl senden und READY abwarten. Ersten Test in freiem
Raum, Nocke abnehmen und Welle markieren. ESP startet ohne Bewegung.

```text
help
settings
check
free 240 1600 15
free -240 1600 15
```

Nur bei UART OK, freien Fahrten und PULSE_LIMIT sowie next_seek=allowed-once
fortfahren. Das SG-Minimum muss mindestens 38 betragen (2*15 + 8).
Einmal den Versuch ohne Nocke als Kontrolltest durchführen: seek mit
gleicher Richtung wie unmittelbar vorangehende free, freier Weg >22,5 Grad,
erwartet PULSE_LIMIT, nicht SG_LOW. Dann ausschalten und Nocke montieren.

### Ein Versuch am Anschlag (Default ramp=200, current=300, confirm=1)

1. Stromlos Nocke sicher befestigen, mechanische Kontaktstellung markieren.
   Tatsächliche Drehrichtung prüfen, sicheren Schaltweg zur Abschaltung
   vorsehen. Nocke 47 Grad vor dem zu prüfenden Anschlag positionieren.
2. Einschalten. check. Keine Auto-Bewegung.
3. free 240 1600 15 (27 Grad) zum Anschlag. Bei negativer Richtung
   free -240 1600 15. Danach ca. 20 Grad echter Freiraum messen!
   Wenn Nocke nicht genau dort steht, Versuch abbrechen und stromlos
   neu ausrichten. Keine weitere Freifahrt Richtung Anschlag anhängen.
4. Nur wenn PULSE_LIMIT, completed=240, next_seek=allowed-once,
   genau einmal seek 200 1600 15 (bzw. seek -200 1600 15).
   Maximaler Sollweg 22,5 Grad; nominell 2,5 Grad Überweg bei wirklich
   gemessenen 20 Grad Freiraum. Keine weiteren seek-Kommandos.
5. Nocke muss sichtbar ankommen, die Firmware muss SG_LOW melden
   und vor der Weggrenze abschalten. SG_ZERO ist Schutzstopp, aber nicht
   gleichwertiger Beleg einer regulären Schwellenerkennung. PULSE_LIMIT
   bedeutet keine erfolgreiche Erkennung; keine Wiederholung gegen
   den bereits berührten Anschlag. Mechanische Schäden, Fehlauslösung
   vor Kontakt, UART-Fehler oder kein Stopp: Versuchsreihe unterbrechen.
6. Versorgung AUS, Nocke manuell zurück in sicheren Startbereich für
   nächste Fahrt. Nicht gegen einen unter Spannung stehenden Motor drehen.
   Nach Neustart check und Ablauf wiederholen. Zweite Richtung analog.

Zunächst 1x je Richtung beobachten; dann 5x je Richtung, bei Erfolg
auf 10x je Richtung ausbauen, abwechselnd. Protokoll vollständig speichern.
Keine unbeaufsichtigten Serien. Automatische Rückfahrt ausschließlich im gesonderten Prüfskript unten. Vorläufig
erwartet freier SG-Bereich 46..74 aus realem 1.0.0-Log, Kontaktwert 26,
Schwelle 15 als Hypothese. Kein Nachweis der mechanischen Position durch
STEP-Zähler! Freigabeziel 10/10 je Richtung mit beobachtetem Kontakt,
kein Fehlstopp, kein PULSE_LIMIT, kein Treiberfehler/Schaden.
Wenn SG_LOW vor Berührung auftritt oder am Anschlag kein SG_LOW entsteht,
nicht Frequenz/Strom/Schwelle blind ändern; Logs auswerten. Kein Beweis,
dass StallGuard auch unter Pumpenlast bzw. im Gehäuse funktioniert.

## 5 · Automatischer Test (12 Fahrten, je 6 pro Richtung)

Nur trockener, beaufsichtigter Prüfstand ohne Pumpe. Keine Freigabe für
unbeaufsichtigten Lauf. Nocke stromlos etwa 180° vor der ersten Kontaktseite
positionieren (bei 340° Gesamtweg ungefähr die Mitte). Der tatsächliche
freie Winkel muss ungefähr 330–350° betragen; bei abweichender Mechanik
`--span-deg` und `--start-deg` korrigieren. In erster Runde Richtung
mit einer vorherigen freien Einzelfahrt (Nocke ab bzw. sicher frei) prüfen.
Bei Kontakt, der nicht sofort zu Abschaltung führt, Versorgung ausschalten.

Flashen wie oben, aber Monitor nicht starten bzw. mit Ctrl+C schließen:

```bash
bash scripts/build-flash.sh --port COM5 --no-monitor
bash scripts/auto-stallguard.sh --port COM5 --span-deg 340 --start-deg 180
```

START eingeben. Abbruch: Strg+C oder unabhängige Spannungsabschaltung.
Erster Sollweg 180° ±15°, Übergang zur gegenüberliegenden Anschlagseite
340° ±12°, kurze Wiederholungen ±5°. Bei genauer gemessenem Hauptwinkel
`--cross-tolerance-deg 5` wählen. Wenn erste Richtung negativ sein soll,
`--direction=-` ergänzen. 3200 STEP pro Umdrehung (1,8° Motor, 16 µSteps,
direkter Antrieb). Kein Encoder: Sollweg ist kein gemessener mechanischer Winkel.
Kein automatischer Wiederholversuch nach Fehler und kein Fahren nach
abgebrochenem Kontaktversuch. Neustart nur nach stromloser Neueinstellung.

| Geschwindigkeit | Drehzahl | vorläufiges SGTHRS | SG_LOW bei |
|---|---:|---:|---:|
| 800 pps | 15 rpm | 5 | SG_RESULT ≤ 10 |
| 1200 pps | 22,5 rpm | 9 | SG_RESULT ≤ 18 |
| 1600 pps | 30 rpm | 15 | SG_RESULT ≤ 30 |

Je zwei Versuche pro Geschwindigkeit und Richtung. Erste Fahrt 180°,
weitere Fahrten nach Freifahren 30/45/60/75° oder von gegenüberliegendem
Anschlag. Bei jeder Fahrt wird eine neue UART-Prüfung durchgeführt.
Rückfahrt vom Kontakt: 1600 pps, 300 mA Soll-RMS, bei Freifahrtende keine
Haltekraft. Der neue dedizierte `probe`-Befehl fährt ohne Neustart der
Rampe durchgehend über bis zu 3200 Impulse / 360° bei 800–1600 pps; jede
Fahrt hat ISR-Pulslimit, unabhängiges Zeitbudget <=4,25s und sofortige
Abschaltung bei SG_LOW/SG_ZERO/UART-Fehler. Erfordert neues check vor jeder
erweiterten Suchfahrt. Die normale free/seek-Befehlsgrenze bleibt unverändert.
Die längere Suchfahrt ist ausdrücklich nur zulässig, wenn der Anlauf
mechanisch frei ist. Kein automatischer Versuch mit 400 pps, da deine
bisherigen Freifahrten bei dieser Geschwindigkeit Fehlstopps zeigten.

PC-Skript kontrolliert jede einzelne Antwort auf READY, gültige Treiber-
Diagnose, SG_LOW im erwarteten Wegfenster und mindestens drei zeitlich
getrennte freie RUN-Stichproben vor dem Kontaktfenster (Reserve +8).
Bei SG_ZERO, zu frühem/zu spätem Stopp, PULSE_LIMIT, unzureichender
Baseline, Timeout oder UART-Fehler wird die Reihe beendet. Die physische
Anschlaglage ist nicht durch Software messbar: CANDIDATE ist ein
plausibler Schwellwertstopp, nicht die Garantie tatsächlicher Berührung.
Beobachte jeden Kontakt; bei Abweichung sofort abbrechen. Das Protokoll
steht in logs/sgbench_auto_YYYYMMDD_HHMMSS.txt; bitte vollständig senden.
Host-Skripttests: `python tests/native/test_auto.py`. Keine Hardwaretests
durchgeführt; die Schwellen sind Hypothesen aus deinen bisherigen Daten.

## 6 · Entwicklerstruktur

lib/reef_core (C: Bewegungsplanung), lib/reef_app (C: CLI/Controller),
lib/reef_hal (C: HAL-Schnittstelle), src/platform (C++: Timer/TMCStepper).
platformio.ini und scripts wie zuvor. Build: espressif8266 4.2.1,
Arduino ESP8266 3.1.2, TMCStepper 0.7.3. Target d1_mini_stepper,
mini_v5_bench als Alias. Native Tests: bash scripts/host-tests.sh.
bin/ enthält vorgebautes Abbild, SHA256SUMS; Build-Flash baut aus Quellen.
QA enthält Tests und Build-Report, kein Nachweis echter Hardwareausführung.
