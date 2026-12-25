# Beide Anschläge bei durchgehender Bestromung

## Ausgangspunkt vom 24.12.2026

[Originaldaten 1.0.13](../../measurements/v1.0.13/test113_20261224_152327_127975) und [Reproduktion](../../tools/replay113.py). Ein trockener Prüfstandslauf auf COM5 mit 250 mA Sollwert, 1200 Pulsen/s, 16 Mikroschritten und negativer Heimrichtung. Bei 1.0.13 wurde nur die Heimseite gesucht. B deaktivierte am Anschlag die Endstufe, C hielt sie bis zum Ende des Rückzugs aktiv. Nach dem Lösen deaktivierten beide die Endstufe.

| Rückzug in Pulsen | Rückweg minus Soll B | Rückweg minus Soll C |
|---:|---:|---:|
| 128 | +67 | +57 |
| 160 | +67 | +66 |
| 192 | +55 | +66 |
| 224 | +65 | +65 |
| 256 | +65 | +65 |
| Mittel | +63,8 | +63,8 |

Die zehn langen Anfahrten lagen im Mittel 64,0 Pulse über Soll, die zehn kurzen Rückfahrten 63,8. Alle 20 tragen LATE. Die erste Suche lag +74 innerhalb ihres eigenen Fensters. Alle 21 Suchfahrten erreichten SG = 0. In 1914 freigegebenen Messfenstern außerhalb der Suchfahrten war das Minimum 32. Die Nocke stand nach der letzten Wegfahrt von 1400 Pulsen laut Sichtprüfung ziemlich genau mittig. Das ist keine vermessene Winkelposition.

Die Daten zeigen keinen klaren Vorteil einer Rückzugsweite oder Stromvariante. Es gibt je Kombination nur einen Wert. MSCNT ist zyklisch und misst die mechanische Welle nicht. Der Versatz nahe einer elektrischen Periode erlaubt keine pauschale Korrektur um 64 Pulse.

## Versuchsablauf 1.0.14

Die Vorgabe für den Regelbetrieb lautet, den Motor auch bei Richtungswechsel und Stillstand bestromt zu lassen. Dieser Prüfstandslauf hält ENN ab der ersten Aktivierung bis zur letzten Mittelanfahrt durchgehend auf LOW. IHOLD und IRUN stehen auf 7, die Vorgabe im Skript beträgt 250 mA bei 1200 Pulsen/s. IOIN wird nach jeder Teilfahrt im Haltezustand geprüft. Die Firmware kontrolliert damit die Treiberpins, der reale Spulenstrom ist nicht gemessen. Am Testende oder bei Fehler schaltet der Prüfstand ab.

Die Wörter links und rechts sind logische Namen. Links ist die bisherige negative Heimrichtung, rechts die Gegenrichtung. Die reale Orientierung hängt vom Aufbau ab.

1. Ab der manuell markierten Mitte direkt nach links. Keine separate Probe oder Aufwärmsequenz. Erwartet werden 1280 bis 1620 Pulse, Begrenzung auf 1640.
2. Zehnmal nach rechts und zurück nach links. Pro Richtung erst um 128, 160, 192, 224 oder 256 Pulse lösen, anschließend ohne Abschalten in derselben Richtung suchen. Die fünf Werte wiederholen sich einmal. Der Weg ist die Summe aus Lösen und Suche. Jede Strecke hat ein Limit von insgesamt 3120 Pulsen.
3. Vier reproduzierbar pseudozufällige Zwischenziele ab der linken Referenz anfahren. Startwert 114 liefert die Sollpositionen 1897, 956, 1985 und 961 Pulse. Zurück nach links suchen. Zulässiges Fenster für diese Rückkehr ist 865 bis 1089 bei maximal 1121 Pulsen.
4. Eine zusätzliche Kontrollrunde in beide Richtungen mit 128 Pulsen Rückzug. Die Mitte ab links ist der gerundete halbe Median der 22 gemessenen Gesamtwege. Es wird keine Offsetkorrektur angewendet. Abweichungen vom erwarteten Weg 2920 bleiben sichtbar.
5. Sichtkontrolle nach der Mittelanfahrt. Den tatsächlichen Kontakt an beiden Seiten, Geräusche, mögliche Erwärmung und Endposition dokumentieren. Eine Differenz zwischen bestromter und entspannter Endlage ist separat zu vermerken.

## Kriterien und Auswertung

Je Gesamtweg gelten vorläufig 2760 bis 3096 Pulse. Über alle Messungen beider Richtungen sind höchstens 96 Pulse Spannweite zugelassen. Diese Grenzen sind auf den bisherigen 329°-Aufbau zugeschnitten. Bei einer Abweichung, fehlendem Treffer, SG-Nullwert nach der Rampe in einer Freifahrt, unerwartetem Pinzustand oder Treiberfehler stoppt der Lauf. Ein gültiger SG-Nullwert nach der Anlaufphase kennzeichnet eine mögliche Blockade. Die optische Beobachtung bleibt wichtig.

Die 51 Teilfahrten sind durch Haltephasen für Messwertausgabe und Prüfung getrennt. Das Hostskript bestätigt jede der ersten 50 Fahrten einzeln. Für die Antwort nach NEXT gilt eine Sekunde. Timer1 begrenzt das Halten je Übergang unabhängig auf etwa drei Sekunden. Eine laufende Fahrt kann bei USB-Verlust noch bis zum Pulslimit weiterlaufen. Keine automatische Wiederaufnahme nach einem Fehler.

In travel.csv stehen die beiden Richtungen getrennt mit Runde, Rückzug, Suchpulsen, Gesamtweg, Differenz zum Soll und MSCNT. Runden 1 bis 10 mit Runde 11 nach den Zwischenpositionen vergleichen. summary.csv enthält alle Teilfahrten, samples.csv die SG-Fenster und serial.txt das Rohprotokoll. Ein vollständiger Lauf belegt keine winkelgenaue Kalibrierung. Es gibt noch keine Hardwaremessung der 1.0.14 und keine Freigabe für Pumpe oder Wasser.

## Ergebnis am Gerät

Zwei Läufe am 25.12.2026, siehe [Halten115.md](Halten115.md). Der Nutzer bewertete den zweiten Lauf als gut.
