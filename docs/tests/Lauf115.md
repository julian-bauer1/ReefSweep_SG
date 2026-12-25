# SGbench 1.0.15 · Messlauf vom 25.12.2026

[Originaldateien](../../measurements/v1.0.15/test115_20261225_102351_996234/) aus test115_20261225_102351_996234.zip, Start 10:23:51 laut Dateinamen. D1 mini, COM5, 1200 Pulse/s, 250 mA Sollwert, 3200 Pulse/U. Ausgangslage auf der Mittelmarkierung. Trockener Prüfstand. Keine Messung von Last, Temperatur oder Wellenwinkel.

## Ergebnis

Alle 302 Abschnitte der Hauptsequenz und 30 × 2 Abschnitte der Neuinitialisierung endeten mit OK. Die 51.795 SG-Abfragen enthalten Anfahrphasen. Nach der Ausblendung lag bei jeder der 181 Suchfahrten genau eine Null am Ende vor. In 11.717 ausgewerteten Abfragen der 181 freien Fahrten gab es keine Null. Kein protokollierter Fehler und kein vorzeitiger Halteinterrupt. Der Befund erklärt den [Abbruch in 1.0.14](Halten115.md) noch nicht.

Der Bediener sah Start und Ende mittig, bei Stichproben leise Kontakte. Keine durchgehende Sichtprüfung. Ein SG-Stopp ist kein unabhängiger Nachweis für mechanischen Kontakt.

| Größe in STEP-Pulsen | n | Min–Max | Mittel | Median | σ der Messreihe |
|---|---:|---:|---:|---:|---:|
| Gesamtweg rechts | 50 | 2931–2945 | 2937,40 | 2935 | 4,81 |
| Gesamtweg links | 50 | 2930–2946 | 2938,24 | 2938 | 5,13 |
| Beide Richtungen | 100 | 2930–2946 | 2937,82 | 2935 | 4,99 |
| Mehrweg bestromt | 50 | 57–72 | 63,12 | 63 | 3,80 |
| Mehrweg nach Neuinitialisierung | 30 | 60–71 | 64,13 | 64 | 1,65 |

Gesamtweg = Freifahrt (128, 160, 192, 224 oder 256 Pulse) plus anschließende Suche am gegenüberliegenden Anschlag. Mehrweg = erneute Suche am selben Anschlag minus vorherige Mittelanfahrt. Der erste Start von Hand ist davon ausgenommen. In den 30 init-Blöcken beträgt der Bezug jeweils 1467 Pulse. ENN deaktiviert den Ausgang zwischen diesen Blöcken. Es gab keinen angeforderten Neustart des D1 mini und keine automatische Unterbrechung der Versorgung.

Der gemeinsame Mittelwert von +63,50 Pulsen bei 80 Rückfahrten stützt die Hypothese einer elektrischen Periode. Er trennt Ausrichtung beim Anfahren, mechanisches Spiel und Verzögerung bis zum Stopp nicht. Keine pauschale Positionskorrektur. Geometrie und Firmware bleiben unverändert.

## Reproduktion und nächste Prüfung

Im Projektordner zuerst die Prüfsummen mit `python tools/measurements.py` kontrollieren, dann `python tools/replay115.py` ausführen. Die Auswertung prüft Reihenfolge, Fahrbefehle, Pulsfenster, SG-Daten, Diagnose und Abschlussmeldungen der archivierten Sitzung.

Vor einem Dauerbetrieb sind der Einbau mit Führung und Dichtung, Temperatur im geschlossenen Gehäuse, definierte Last und gleichzeitiger Netzwerkbetrieb separat zu prüfen. Aus dem Lauf ergibt sich keine Freigabe für Wasser oder Pumpenlast.
