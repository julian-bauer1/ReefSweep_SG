# Rückzug am Heimanschlag

## 24.12.2026 · Befund unter 1.0.12

[Originaldaten](../../measurements/v1.0.12) und [Auswertung](../../tools/replay112.py). Trockener Prüfstand ohne Zusatzlast. 250 mA Sollwert, 1200 Impulse/s, negative Heimrichtung, 16 Mikroschritte. Zeit nach Dateinamen.

| Lauf | Letzte Anfahrt | Erste Suche, Δ | Gesamtweg bei Soll 1400 | Δ | Freie SG-Fenster |
|---|---|---:|---:|---:|---:|
| A 15:12:26 | direkt | +12 | 1459 | +59 | 542 |
| B 15:13:10 | COM9 nicht geöffnet | – | – | – | 0 |
| B 15:13:21 | stromlose Pause | +11 | 1468 | +68 | 649 |
| C 15:13:51 | bestromte Pause | +73 | 1469 | +69 | 648 |

Der erste B-Start lieferte keine Motorfahrt. COM5 ist der richtige Anschluss. In B und C meldete die Firmware jeweils 609 ms vor der Neustartsequenz. Bei allen drei gültigen Läufen bestätigte der Bediener den Anschlagkontakt am Ende und beschrieb den Motor als durchgehend sehr leise. Eine akustische Präferenz gab es nicht. Der Kontaktzeitpunkt wurde nicht unabhängig gemessen.

In 1839 freigegebenen Messfenstern aus Aufwärmfahrten und den freien Teilanfahrten von B/C lag das Minimum bei 32. Sechs Suchfahrten endeten mit SG = 0. Die Software stufte die drei letzten Anfahrten als LATE ein. B und C unterschieden sich um einen Puls. Der Zwischenstopp allein erklärt die Abweichung kaum, da A ebenfalls +59 zeigte. Pro Variante liegt nur ein Lauf vor.

Das deskriptive Mittel zusammen mit +67 und +58 aus 1.0.11 beträgt +64,2 Pulse. Die fünf Versuche nutzten unterschiedliche Fahrprofile. Die Nähe zu einer elektrischen Periode ist eine Hypothese. MSCNT ist zyklisch und erfasst keinen mechanischen Winkel. Aus der Differenz von Zählerständen folgt kein unabhängiger Nachweis für Schrittverluste. Kein pauschaler Abzug.

## 1.0.13 · Versuchsplan ohne Zusatzlast

Fragestellung ist jetzt der Einfluss des Lösens **direkt am Anschlag**. Unter 1.0.12 lag die untersuchte Pause 200 Sollpulse vor dem Anschlag. B und C bezeichnen in 1.0.13 ausschließlich den Zustand zwischen dem ersten SG-Stopp eines Paares und dem Rückzug. Nach dem Rückzug wird in beiden Fällen abgeschaltet.

1. Einmal mittig starten. Die 170-Puls-Probe, erste Referenzsuche, 128 Pulse lösen und fünf Aufwärmfahrten auf 1400, 200, 1400, 200, 1400 bleiben erhalten.
2. Zehn Fälle in der Reihenfolge 128 B/C, 160 C/B, 192 B/C, 224 C/B, 256 B/C. Jede neue Annäherung sucht über höchstens 1528 Pulse den Heimanschlag. Die Sollstrecke beträgt 1400 Pulse.
3. B schaltet den Treiber beim Treffer aus. C hält ihn bis zum und während des Rückzugs aktiviert. IHOLD und IRUN stehen jeweils auf 7. Der Rechner bestätigt die erste Fahrt automatisch. Auf die Bestätigung wartet der Controller höchstens 500 ms. Nach mindestens 350 ms folgen die Phasenprüfung und die Neustartsequenz mit 150 ms bestromtem Stillstand. Ein unabhängiger Timer begrenzt die Haltephase zusätzlich auf ungefähr drei Sekunden.
4. Nach dem Rückzug um n Pulse zur gleichen Seite zurückfahren, SG-Stopp suchen, bei n + 128 begrenzen. Auswertung als gesendete Pulse minus n. Danach 1400 Pulse vom Anschlag weg, auch nach Fall zehn. Die Endposition ist nur ungefähr mittig. Keine automatische Winkelkorrektur.
5. Die Ausgabe in comparison.csv enthält pro Paar den ersten Anfahrweg, beide elektrischen Stopp-Phasen, den MSCNT nach dem Lösen und vor Wiederanfahrt, die Pausenmessung sowie den Rückweg mit Rohabweichung. summary.csv protokolliert auch die Anfahrten. samples.csv und serial.txt enthalten die Rohdaten. Die Pause umfasst den Abschnitt bis zur zweiten Phasenprüfung, nicht den kompletten Abstand zwischen STEP-Flanken.

## Grenzen und Interpretation

Nur für diesen Vergleich wird zwischen Bewertung und Abbruch unterschieden. Bei den zehn Paaren bleibt ±40 das OK-Fenster. +41 bis +96 ist LATE und wird für die weitere Messung zugelassen. So kann der bereits beobachtete Versatz aufgezeichnet werden. Die Grenzen sind vorläufig und keine Freigabekriterien. Außerhalb von −40 bis +96, bei ausbleibendem SG-Treffer, unerwartetem SG-Stopp beim Lösen oder Wegfahren, ungültiger Phase oder Protokollfehler endet der Versuch. Die initiale Referenz aus der manuell markierten Mitte behält die frühere Toleranz ±180. Bei USB-Verlust kann eine laufende Teilfahrt bis zum Pulslimit weiterlaufen.

Die kürzeste Rückfahrt hat wenig Messweg nach ihrer Rampe. Ein verpasster früher Kontakt kann deshalb den Vergleich beeinflussen. Die fünf Distanzen testen zwei verschiedene Restklassen modulo 64. Paarweise B gegen C und die Abweichung gegen den Rückzug auswerten. Je Kombination gibt es nur eine Beobachtung pro Durchlauf. Vor einer Änderung an der Referenzkorrektur mit anderer Reihenfolge und unabhängiger Positionsbeobachtung wiederholen. Keine Last- oder Gehäusefreigabe.
