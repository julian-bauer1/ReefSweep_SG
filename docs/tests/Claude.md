# SGbench · Auswertung vom 24.12.2026

## Zwei verschiedene 1.0.9-Stände

Der bisherige Tag v1.0.9 enthält den separaten 360°-Versuch. Die folgenden Daten gehören zur Claude-Reihe ab v1.0.8. [Rohdaten](../../measurements/v1.0.9-claude) und [Grafik](sg_referenzfahrten.png) sind unverändert. Die Zeitangaben stammen aus den Dateinamen.

- 11:50:24 · Abbruch nach der ersten Fahrt. MSCNT 98 → 776 bei −170 Pulsen. Die Abweichung vom idealen Zählraster beträgt sechs Zähler. Die ursprüngliche exakte Prüfung ließ die Richtung undefiniert. Der nachgereichte Fix akzeptiert bis zu 16 Zähler.
- 11:56:38 · 61 abgeschlossene Fahrbefehle bei 250 mA Sollwert, ohne zusätzliche Last. Der Nutzer bestätigte die Mittelmarke am Ende. Die 150 ms bestromte Ruhezeit, das Aufwärmen und der Strom wurden nicht einzeln variiert. Ihr Einfluss ist offen.

## Rechenweg

Mit `python3 tools/replay109.py` die Sollposition nach jedem Anschlag auf 0 setzen und alle folgenden vorzeichenbehafteten Aufträge inklusive 128 Pulsen Rückzug summieren. Vor Home 1 ergeben sich 1460 − 550 − 292 + 786 − 562 = 842 Pulse. Die Messfenster bezeichnen das erste gültige SG = 0 nach der Rampe.

| Fahrt | Sollweg | Messfenster | Ende minus Soll | Ende minus (Soll + 42) |
|---|---:|---:|---:|---:|
| 1 | 842 | 872–883 | +41 | −1 |
| 2 | 1914 | 1947–1958 | +44 | +2 |
| 3 | 476 | 507–518 | +42 | 0 |
| 4 | 2184 | 2218–2228 | +44 | +2 |
| 5 | 1660 | 1699–1709 | +49 | +7 |

Die gestrichelten Linien der gelieferten Grafik und die Tabelle im Gespräch entsprechen dem Sollweg plus 42 Pulsen. Dieser Zuschlag ist im übergebenen Python-Skript nicht als mechanische Kalibrierung belegt. Die Streuung über acht Pulse ist keine Genauigkeitsmessung der Welle. Ein SG-Nullwert kennzeichnet einen Verdacht auf Kontakt. Auch Last kann das Signal verändern.

In 2775 freigegebenen Messfenstern aus center, warmup, free, random und end_center trat keine Null auf. Davon entfallen 2369 auf free und random. Bei 1200 pps lag das Minimum in beiden Richtungen bei 32. Die Stichproben sind zeitlich abhängig. Fünf Rückfahrten stammen aus einem einzigen Versuch.

## Von 1.0.10 zu 1.0.11

1.0.10 führt seek mit Stopp beim ersten gültigen SG-Nullwert ein. Die erste Suche fährt jedoch starr ans Pulslimit. Nach MISSED oder LATE nimmt das Skript die Referenz erneut an. Bei EARLY folgt eine weitere Fahrt ohne SG-Stopp. Der Aufwärmablauf wechselt gegenüber 1.0.9 auf 1200 pps. Für 1.0.10 liegen keine Hardwarelogs vor.

1.0.11 übernimmt den Bewegungsalgorithmus der 1.0.10. Die Firmware unterscheidet sich im Versionsbanner und Hilfetext. Die wesentlichen Änderungen liegen im Hostskript. Ohne Last, 1200 pps, 250 mA, negative Heimrichtung, Start in der markierten Mitte. Für die andere Seite ist --home 1 möglich. Der 170-Puls-Probelauf und das Lösen um 128 Pulse sind begrenzte drive-Fahrten. Suche und Freifahrt nutzen seek. Beim aktiven Stopp entfällt die bisherige feste elektrische Endphase. Die Referenz kann sich dadurch verschieben.

1. Nach der Probe beträgt der erste erwartete Weg 1290 ±180 Pulse. Aufwärmen bis Position 1400 und zurück auf 200, dreimal. Bei jeder erneuten Heimfahrt gilt zunächst ±40. Keinen 42-Puls-Abzug anwenden. Ein früher Abbruch ist ein verwertbares Ergebnis.
2. Zweimal den gegenüberliegenden Anschlag suchen. Schätzwert = 128 + gesendete Suchpulse. Plausibilitätsbereich 2920 ±150, Differenz der zwei Werte höchstens 40. Das sind vorläufige Prüfgrenzen für diesen Aufbau. Der kleinere Schätzwert bestimmt die Zielpositionen.
3. Je Zyklus vier Zufallsfahrten mit mindestens 200 Pulsen rechnerischem Randabstand, dann Referenzfahrt. Bei unplausiblem Kontakt, fehlendem Treffer, Treiberfehler oder SG-Null in der Freifahrt endet der Ablauf. Keine automatische Korrekturfahrt. Den tatsächlichen Endstand separat notieren.
4. Erst nach manueller Prüfung von Mittelmarke und Logs den Versuch mit --cycles 30 wiederholen. Lastversuche mit definierter externer Bremse, Gehäuse und Pumpe bleiben eigene Versuchsreihen. Keine Fingerbremse. Keine Übertragung der Weggrenzen auf andere Mechanik ohne Vermessung.

Die Hosttests simulieren serielle Antworten, keine Motorphysik. Sie decken beide Heimrichtungen, fünf und 30 Zyklen sowie EARLY, LATE, MISSED, unerwarteten Stopp und Treiberfehler ab. Zielbuild und physische Prüfung bleiben offen.
