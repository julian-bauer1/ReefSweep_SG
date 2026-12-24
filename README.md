# SGbench 1.0.10: Weg messen und Langzeittest

    bash scripts/run110.sh --port COM5

Keine Tastatureingabe. Bremsphasen werden angesagt (--no-load lässt sie weg, --cycles N Runden ohne Last).
Finger nur seitlich an die Nocke, nie zwischen Nocke und Anschlag. 12 V erreichbar, Strg+C bricht ab.

---

# SGbench 1.0.9: Anschlag-Referenz, ohne Eingaben

    bash scripts/run109.sh --port COM5

Baut, flasht und testet am trockenen Prüfstand (329°, 3200 Pulse/U). Keine Rückfragen. Optionen: --home 1 (andere Seite), --ma 200|250|300, --cycles N.
Die erste Referenzfahrt kann bis zu ca. 3 s gegen den Anschlag rattern. Hände weg, 12 V erreichbar. Strg+C bricht ab.
Ohne Sensor wird die Position nicht geprüft. test108.sh passt nur zu Firmware 1.0.8.

---

# ReefSweep SGbench 1.0.8 · Vergleich am trockenen Prüfstand

Nur für den offenen, fest montierten 1.0.7-Prüfstand, D1 mini, TMC2209 R110 und Direktantrieb mit 3200 Impulsen/U, ca. 329° nutzbarem Weg. Keine Pumpe, kein Wasser. Aufsicht und unmittelbar erreichbare Trennung der Motorversorgung. Hände und lose Teile vom Antrieb fernhalten. Keine Last durch Festhalten oder absichtliches Verklemmen. Bei Knacken, anhaltendem Druck, Erwärmung oder falscher Bewegung sofort Motorversorgung trennen. Strg+C fordert Abbruch über USB an, ist kein Not-Aus. USB-Ausfall kann die aktuelle Teilfahrt bis zum Limit zulassen. Keine Motorstecker unter Spannung ändern.

## Git Bash

Neuer Ordner, Monitor schließen. Im entpackten Ordner mit platformio.ini ausführen.

    bash scripts/build-flash.sh --port COM5 --no-monitor
    bash scripts/test108.sh --port COM5

Plan ohne Portzugriff mit --list ansehen. Mit --phases AC nur die beiden Phasen ohne Bremse fahren, mit --phases BD die beiden mit Bremse. Im Gesamtlauf die Bremse vor C entfernen und vor D wieder anbringen. Ohne geeignete Bremse nur AC testen. Nach Boot keine Bewegung. Firmware nimmt nur das Prüfprotokoll der 1.0.8 an. Alte Skripte und Module sind für Regressionstests enthalten.

Vor dem ersten Start bei getrennter Motorversorgung die Mitte zwischen den Anschlägen markieren. Vor jedem w Nocke ohne Gewalt mittig (±3°) einstellen, Weg frei, Hände weg, 12 V wieder an. USB für den Dialog angeschlossen lassen. Wenn die serielle Verbindung neu startet, Test neu beginnen. Keine Anschlagfahrt aus unbekannter Lage.

## Reihenfolge

A und B fahren frei ab Mitte +72°, zurück zur Mitte, −72°, Mitte. A ohne, B mit einer vor dem Start bei abgeschalteter Motorversorgung montierten, leichten und gleichmäßigen Reibbremse, z.B. einem fest eingespannten Filzstück an einer glatten Scheibe fern der Nocke. Es darf nichts eingezogen werden. Keine starre Blockade. Ein w startet bis zu sieben Fälle automatisch. Vor jeder Phase Lastzustand prüfen. Ein SG-Stopp ist hier eine Lastreaktion. Auch bei COMPLETE auf tatsächliche Bewegung und Rückkehr achten. Sichtkontrolle am Ende der Gruppe oder nach Abbruch.

C und D prüfen zuerst ohne und dann mit derselben Bremse den Anschlag. Je Fall aus Mitte ca. 164° zur jeweiligen Seite, maximal 1540 Pulse. Nach plausibler SG-Meldung automatisch 533 Pulse lösen und erneut anfahren (max. 613 Pulse), zweimal. Anschließend Motor aus. Nach jedem Fall Anzahl wirklich beobachteter Kontakte 0–3 oder u eingeben. Danach neu zentrieren. Die 3 Treffer sind Versuchsbeobachtungen und ergeben keine Freigabe. Die Software setzt keine Referenz. Bei jeder Positionsangabe handelt es sich um Sollimpulse.

Bei 300 mA Soll jeweils 800, 1200, 1600 pps, nur A/B auch 2400 und 3200. Zusätzlich 200 und 250 mA bei 1200 pps. Lösen immer mit 1200 pps. Stromstufen 5, 7, 8 im Treiber, keine gemessenen Ströme. SGTHRS 5/12/16/25/35 in aufsteigender Geschwindigkeitsfolge, beim Lösen 8. Beim Anfahren vor Erreichen des Messfensters wird SG ausgeblendet. Versuchsparameter, keine validierten Schutzschwellen.

## Fehler und Protokolle

FREE_LOAD oder RELEASE_LOAD bedeutet ein SG-Ereignis auf einer geplanten freien Strecke. EARLY und LATE sind Treffer außerhalb der Prüffenster 1375–1532 bzw. 461–605. MISSED bedeutet Pulsgrenze ohne verwertbaren Treffer. Bei diesen Ergebnissen oder unbestätigten Kontakten n für nächsten Fall oder r für bis zu drei Wiederholungen nach erneuter Einrichtung. s überspringt, q beendet. Kein erneutes Drücken in unbekannter Position. Kommunikationsfehler, Treiberfehler, unplausible Daten und Zeitüberschreitungen stoppen die Serie. Kein blinder 360°-Lauf. Keine Kraftmessung ohne externes Messgerät.

Unter logs entsteht eine ZIP mit serial.txt, samples.csv, summary.csv und vergleich.csv. offset ist bei der ersten Suche die Differenz zu 1460, danach zu 533. Für die Hypothese um 64 Pulse zählen die Wiederanfahrten. vergleich.csv vergleicht pro Richtung, Geschwindigkeit und Strom die niedrigsten freien Werte mit dem höchsten Endwert optisch bestätigter Dreiergruppen. gap ist deren Differenz. Leere Felder bedeuten fehlende Daten. Das ist rein beschreibend, da Abschaltschwellen die Daten begrenzen und die Kontaktposition nicht gemessen wird. Fehlversuche in summary.csv mitbewerten. Der Controller kann eine Blockade im passenden Wegfenster nicht sicher vom Anschlag unterscheiden.

QA enthält Build und Hosttests. scripts/qa108.sh prüft Bewegungsplanung und simulierte Protokolle einschließlich Fehlerinjektion. Kein realer Hardwaretest.
