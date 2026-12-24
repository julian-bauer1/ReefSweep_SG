# ReefSweep MINI · SGbench 1.0.4

Beaufsichtigter trockener Prüfstand. Keine Freigabe für Aquarium, unbeaufsichtigten
Betrieb oder Betrieb mit Pumpe. D1 mini, TMC2209 mit R110 (0,11 Ohm), UART Adresse 0,
STEP D5, DIR D6, EN D7, RX D1, TX D2 über 1 kΩ. 16 Mikroschritte, 3200 Pulse/U,
Direktantrieb. Motorstrom-Sollwert wie bisher 300 mA. Abweichenden Wicklungswiderstand
vor Erhöhung klären. Keine automatische Bewegung beim Einschalten.

## Git Bash

Neues Verzeichnis verwenden. Monitor schließen. Vor dem Flashen Motorversorgung
abschalten, Rückspeisung zwischen 5-V-Wandler und USB ausschließen. Nie Bauteile
oder Motor unter Spannung stecken. Im Ordner mit platformio.ini ausführen.

    bash scripts/build-flash.sh --port COM5 --no-monitor

USB-Verbindung für Protokollierung. Mechanik sichern, unabhängige Abschaltung
griffbereit halten, Hände weg, 12 V wieder einschalten. Für den allerersten Hardwaretest
frei zwischen den Anschlägen beginnen. Kein Winkel muss eingestellt oder eingegeben werden.

    bash scripts/cal104.sh --port COM5

START autorisiert bis zu 13 Bewegungen. Die erste Richtung ist Minus. Bei unerwartetem
Druck, anhaltendem Knacken oder Bewegung sofort Motorstromversorgung trennen.
Strg+C versucht einen Abbruch, ist kein sicherer Not-Aus. Bei FAIL nicht blind neu
starten. TXT und CSV aus logs sichern. HOLD_VERIFY bedeutet, dass Stillstand
oder die erwartete Stromstufe nicht bestätigt wurde. DRV_STATUS mitliefern.
Alte auto-stallguard-Profile sind nur für Diagnose, sie nutzen den neuen Haltemodus nicht.

## Ablauf und Grenzen

ESP übernimmt Messung und Bewertung. PC protokolliert und quittiert jede Übertragung
automatisch vor einer weiteren Fahrt. Fehlende Quittung führt zum Abschalten.
Timer1 begrenzt die Haltephase ab STEP-Stopp auf ca. 3 s. Kein Halten nach Abschluss.
Beim Kontakt setzt die Firmware beide Stromskalen über UART auf 3 statt 8,
prüft IFCNT sowie nach 160 ms CS_ACTUAL und Stillstand. Vor dem nächsten Start
werden beide auf 8 gesetzt. Die Software prüft Register, keine physische Strommessung.
Der reduzierte Strom wirkt erst nach dem UART-Schreiben.

800 pps, Startschwelle 5 nach den bisherigen Prüfstandslogs. Anlauf ab 400 pps.
Die ersten 48 Pulse (5,4° Sollweg) sind von der SG-Auswertung ausgenommen, danach
kommt die UART-Latenz hinzu. Start direkt am Anschlag kann daher Schrittverluste
und Druck verursachen. Wird die Blockade verfehlt, sind bei der Suche bis 3200 Pulse
möglich. Weder SG noch Pulslimit sind ein unabhängiger Positions- oder Personenschutz.

Fahrt 0 sucht nur einen Startkontakt. Fahrten 1–6 lernen je drei Wege pro Richtung.
300° Mindestweg für volle Querfahrten ist eine Plausibilitätsgrenze für diese Mechanik.
Der Antrieb muss unter 360° bleiben. Die letzten 96 Pulse vor der Erkennung sind von
der Freilaufstatistik ausgenommen. Pro Richtung Median der Wege, max. Abweichung
72 Pulse, maximal 108 Pulse Differenz der Mediane. Mindestens 8 SG Abstand zwischen
niedrigstem Normalwert und höchstem Auslösewert. SGTHRS = (Minimum + Ereignismaximum)
ganzzahlig durch vier, höchstens 8. Die Ereigniswerte hängen von der Suchschwelle ab.
Fahrten 7–12 verwenden diese Schwellen, Weglimit Median +115 Pulse, maximal 3200.
Maximal 72 Pulse Abweichung und mindestens 4 SG Reserve im Freilauf erforderlich.
Experimentelle Grenzen, keine garantierte mechanische Genauigkeit.

BENCH_CANDIDATE nennt neg und pos in STEP-Pulsen (Grad = Pulse × 0,1125)
und sg_neg und sg_pos als SGTHRS. Keine dauerhafte Übernahme auf dem ESP.
Die Wiederholbarkeit der kommandierten Pulse beweist keinen tatsächlichen Kontakt.
Jede Richtung visuell prüfen. Nächste Tests erst nach plausibler vollständiger Serie
mit versetzten Starts in beiden Hälften. Später separate Lastvalidierung nötig.

## Prüfung

bash scripts/qa104.sh (gcc, g++, Python 3). Danach optional
python3 scripts/replay104.py /pfad/zu/alten/logs
QA/replay.txt enthält die 15 realen Fahrten vom 24.12. in fünf getrennten Serien.
Die erste Suche war dort 1600 pps, der Treiber wurde zwischen Bewegungen deaktiviert.
Die neun älteren Logs sind nur statistisch erfasst. Kein Log enthält eine komplette
1.0.4-Serie. Tests simulieren Ereignisse, weder Motordynamik noch Registerhardware.
