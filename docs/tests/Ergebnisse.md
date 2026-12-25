# Befunde am trockenen Prüfstand

[Rückzug 1.0.13 und Versuchsplan 1.0.14](Beide114.md)

[Messwerte 1.0.12 und Versuch 1.0.13](Rueckzug113.md)
[Vergleich 1.0.12 und 1.0.11](Vergleich112.md)

[Claude und 1.0.11](Claude.md)

## Versionsverlauf

| Tag | Beobachtungen und Grenzen |
|---|---|
| v1.0.0 | Freifahrt und Suche. Bei 400 pps kam es zu frühen SG-Stopps. Bei 1600 pps lagen beobachtete Minima im Freilauf bei 46–48. Eine Suche endete trotz beobachtetem Kontakt am Pulslimit. Nur aus dem damaligen Konsolenbericht, kein eigener Rohdatensatz im Archiv. |
| v1.0.1 | Acht Sitzungen mit verschiedenen PC-Skriptständen, teils unter demselben Firmwarebanner. Die Bezeichnung des PC-Skripts steht in der ersten Logzeile. |
| v1.0.2 | Ein Protokoll zum automatischen Prüfablauf. |
| v1.0.3 | Fünf Sitzungen mit zusätzlichen Sample-Dateien. Die tatsächliche Startlage kann von einer manuellen Winkelvorgabe abweichen. |
| v1.0.4 | Automatische Kalibrierung ohne exakte Winkelvorgabe. Abbrüche unter anderem bei VALIDATION_LOAD und am Pulslimit. |
| v1.0.5 | UART-Antworten mit gültiger CRC 00 akzeptieren. Ein leeres Telegramm bleibt ungültig. Testvektor IFCNT 174 in tests/native/crc.cpp. Separate Diagnose unter diagnostics. Sechs Kalibrierversuche, ein BENCH_CANDIDATE. |
| v1.0.6 | Acht Serien, 102 Fahrten. Keine gemeldeten UART-Timeouts oder ungültigen Frames. Fünf von fünf unbelasteten Serien und eine von drei mit leichter Last erreichten das Softwarekriterium. |
| v1.0.7 | Vier unbelastete Serien. Alle vier endeten nach 24 Fahrten mit SCATTER vor dem Winkelbetrieb. |
| v1.0.8 | A vollständig, C vorzeitig beendet. Keine Versuche mit Bremslast in diesem Datensatz. |
| v1.0.9 | Geplante Vergleichsserie B/D, optional A/C, separater Schnellversuch. Keine Hardwaremesswerte beim Import. |

## v1.0.6 · Unter Last

Laut Bediener waren 09:18:58, 09:22:50 und 09:23:10 leicht belastet. Die beiden letzten Serien endeten jeweils in RUN 2 bei negativer Querfahrt mit 1200 pps. SG erreichte 28 bei 2910 bzw. 2909 Impulsen. Die Schwelle 20 wurde verfehlt. Bis zur Grenze von 3200 wurden noch 290 bzw. 291 Impulse ausgegeben. Ein späterer Anstieg des SG-Werts beweist kein Freikommen. Die v1.0.7-Fensterregel wurde anhand genau dieser Daten entwickelt. Eine nachträgliche Auswertung derselben Daten ist keine unabhängige Validierung.

## v1.0.7 und v1.0.8 · Hypothese um 64 Pulse

[Maschinelle Auswertung](repeat.json). Nach 533 ausgesendeten Rückzugspulsen werden die Pulse bis zum nächsten gemeldeten SG-Ereignis in Gegenrichtung gezählt. Der erste Suchweg wird ausgeschlossen. Die Differenz ist kein gemessener Rotorwinkel.

- 1.0.7 lieferte 20 Differenzen, davon dreimal +7. Der Mittelwert aller 20 ist 54,75. Nur die 17 oberhalb der alten Toleranz von 40 ergeben 63,18 im Mittel. Diese Auswahl ist verzerrt.
- 1.0.8 lieferte bei 1200 pps negativ +69 und +59, bei 1600 pps positiv +59 und +59. Mittel 61,5, entsprechend 6,92° Sollbewegung. Die letzten SG-Lesefenster umfassen grob 10 bzw. 13 Impulse. 64 Impulse entsprechen bei 16 Mikroschritten vier Vollschritten oder 7,2°. Die Hypothese ist plausibel. Kein pauschales Abziehen von 64.
- Alternativen sind Änderung des Lastwinkels, Nachgeben der Mechanik, Schlupf, Rückfederung, Bewegung beim Stromwechsel und die zeitliche Lage der Messung. Die Suchdaten allein trennen diese Ursachen nicht.

## v1.0.8 · A und C

[Summen](../../measurements/v1.0.8/test108_20261224_100007/summary.csv) und [Rohtext](../../measurements/v1.0.8/test108_20261224_100007/serial.txt). A erreichte 28 von 28 Pulslimits ohne SG-Stopp. Die abschließende Sichtangabe n bezieht sich auf die Gruppenfrage. Somit ist eine mechanisch korrekte Rückkehr zur Mitte nicht bestätigt. In C starteten sieben von zehn Fällen. Zwei vollständige Folgen, vier MISSED und ein EARLY. Der Abbruch nach 894 Pulsen kann auch von einer versetzten Ausgangslage stammen. Bei 1200 pps und 200 mA zeigt die letzte Antwort über Puls 1530–1540 SG 16 bei Schwelle 24. Das ist eine Grenzmessung am Limit, kein bestätigter Kontakt. visual=3 für eine einzelne Anfahrt zeigt, warum die alten Eingaben nicht als sichere Kontaktlabels taugen.

Quelle zum Treiber: [TMC2209 Datenblatt Rev. 1.09, Kapitel 11](https://www.analog.com/media/en/technical-documentation/data-sheets/TMC2209_datasheet_rev1.09.pdf). SG_RESULT ist ein Lastindikator. Auslösekriterium SG_RESULT ≤ 2 × SGTHRS. Höhere Schwellen erhöhen die Empfindlichkeit.

## 1.0.14 und 1.0.15

1.0.14: ein Abbruch beim ersten Haltübergang, ein vollständiger Lauf. 1.0.15 ändert den Halte-Watchdog. Siehe [Halten115.md](Halten115.md). [Hardwaretest 1.0.15](Lauf115.md) mit 362 erfolgreichen Abschnitten, Ursache des früheren Abbruchs weiterhin offen.
