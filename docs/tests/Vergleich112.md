# Warum kommt das zweite SG-Signal später?

## Messungen vom 24.12.2026

Beide [Läufe von 1.0.11](../../measurements/v1.0.11) endeten vor der Wegvermessung. Es wurde kein gegenüberliegender Anschlag vermessen. Der Bediener bestätigte Kontakt bei der ersten und letzten Anfahrt und beschrieb die Fahrt als leise. Die Rückmeldung ist keine unabhängige Winkelmessung und hat keine Zuordnung zu einzelnen Pulsständen.

| Sitzung | Erstes Heimziel nach Probe | Letzte Suche ab Sollposition 200 | Differenz | Ergebnis |
|---|---:|---:|---:|---|
| 145149 | 1281 von 1290 | 267 | +67 | LATE |
| 145949 | 1303 von 1290 | 258 | +58 | LATE |

Das Mittel von 62,5 Pulsen liegt nahe einer elektrischen Periode von 64 Pulsen. Die Ursache bleibt offen. Möglich sind Effekte beim Lösen, beim Abschalten, an der mechanischen Last oder beim Erkennen des Kontakts. Es wird kein Offset abgezogen. MSCNT beschreibt eine elektrische Phase und zeigt keine mechanische Bewegung bei stromlosem Antrieb an.

## Versuchsaufbau 1.0.12

Je Versuch ein unabhängiger Start in der markierten Mitte, negative Heimrichtung, 250 mA Soll, 1200 Pulse/s. Wie zuvor folgen 170 Pulse zur Phasenprüfung, erste SG-Suche, 128 Pulse lösen und fünf Fahrten zu den rechnerischen Positionen 1400, 200, 1400, 200, 1400. Die letzte Anfahrt beginnt dadurch jeweils an derselben Sollposition 60 Pulse vor der rechnerischen Mitte. Frühere Pausen und die Probe bleiben in allen drei Modi gleich.

| Modus | Letzte Anfahrt | Zustand in der zusätzlichen Pause |
|---|---|---|
| A | Durchgehend bis zum SG-Stopp, höchstens 1550 Pulse | Keine zusätzliche Pause |
| B | 1200 Pulse, dann Suche über höchstens 350 Pulse | ENN high, Ausgänge deaktiviert |
| C | Gleicher Weg wie B | ENN low, IHOLD = IRUN = 7, zeitlich begrenzt |

B und C warten nach dem ersten Teilstück auf die automatische Bestätigung vom Host. Der Controller wartet mindestens 600 ms vor der erneuten Phasenprüfung, bricht nach mehr als 750 ms vor dem Neustart ab und wartet bei regulärem Neustart zusätzlich 150 ms bestromt. Die gemeldete Zeit erfasst die Pause vor dem Neustart, keine vollständige Zeit zwischen STEP-Flanken. In C begrenzt Timer1 die Haltephase zusätzlich auf ca. 3 s. Bei verlorenem ACK wird nach spätestens 2,5 s Wartezeit abgebrochen. Die Unterbrechung trennt bei B nur die Motorausgänge. In beiden Modi bleibt die Treiberkonfiguration bestehen. Dadurch ist B kein exaktes Replay der 1.0.11.

Die Suche stoppt beim ersten gültigen SG-Nullwert nach der Rampe. Der Referenzwert für die **gesamte** letzte Anfahrt beträgt 1400 Pulse. Das Fenster ±40 gilt unverändert. EARLY, LATE und MISSED führen zu keiner weiteren Fahrt. Auch bei OK endet die Messung direkt am erkannten Stopp, Ausgänge deaktiviert. Keine errechnete Endposition als reale Winkelposition übernehmen.

## Auswertung

In comparison.csv stehen Pause, Gesamtweg, Abweichung und Endstatus. Bei B und C umfasst der Gesamtweg beide Teilstücke. samples.csv enthält Einzelmessungen mit lokaler Pulszählung je Abschnitt. In serial.txt stehen MSCNT und Treiberdiagnose. summary.csv protokolliert auch Abbrüche vor der letzten Anfahrt. Bei einem Abbruch vor dem Endergebnis enthält comparison.csv nur die Kopfzeile.

Zuerst B und C auf einen Einfluss des Bestromens vergleichen. A gegen B umfasst zusätzlich eine zweite Rampe und eine neue SG-Ausblendung. Falls alle drei ähnlich abweichen, als Nächstes Rückzug und erste Referenz untersuchen. Für belastbare Unterschiede sind Wiederholungen mit veränderter Reihenfolge und unabhängiger Positionsbeobachtung erforderlich.
