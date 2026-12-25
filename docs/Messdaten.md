# Datenvertrag

Vier unveränderte Dateien aus der Sitzung von 1.0.13 erhöhen den Index auf 105 Dateien. Reproduktion mit `python3 tools/replay113.py`. Für 1.0.14 liegen noch keine Hardwaredaten vor.

Für 1.0.11 sind zwei abgebrochene Prüfläufe mit jeweils drei Originaldateien unter v1.0.11 enthalten. Mit den 16 weiteren Dateien der vier Sitzungen von 1.0.12 umfasst der Index 101 Dateien. Der fehlgeschlagene COM9-Start zählt als Sitzung ohne Bewegung. Die Auswertung läuft über python3 tools/replay112.py.
Zusätzlich liegen vier Dateien aus zwei Claude-Sitzungen unter v1.0.9-claude vor. Die separate ursprüngliche v1.0.9 hat weiterhin keine Rohdaten. Auswertung mit python3 tools/replay109.py.

[Messdatenindex](../measurements/index.csv) enthält je Datei Version, Sitzung, Dateiname, Länge und SHA-256. Erster Import umfasst 75 Dateien aus 38 Sitzungen. Es liegen keine eigenständigen Rohdateien für v1.0.0 oder v1.0.9 vor. TXT, CSV und JSON derselben Sitzung sind verschiedene Darstellungen, keine separaten Versuche. Ältere Dateisuffixe (1) oder (2) stammen vom Dateiimport. Versionen v1.0.1 bis v1.0.3 sind anhand der Banner zugeordnet.

- CSV trennt Felder durch Semikolon. Frühere Formate können abweichen. Protokoll und Skript des passenden Tags vergleichen.
- sent zählt STEP-Flanken. delta ist der vorzeichenbehaftete Auftrag. first und last begrenzen die UART-Lesung. us bezeichnet lokale Mikrosekunden innerhalb der Fahrt. settled kennzeichnet die freigegebene Messphase. Doppelte Messwerte müssen keine unabhängigen Beobachtungen sein.
- PULSE_LIMIT ist bei Freifahrt das Ziel, bei Anschlagsuche eine unbestätigte Endlage. CUTOFF ist eine Lesung über die letzte Pulsgrenze. SG_ZERO kann bei gültigem Telegramm auftreten.
- Ab 1.0.9 enthält D beide Richtungen. Richtung über delta auswerten. side bezeichnet den Programmfall. Die Spalte actual_pps_set ist ein Sollwert. Ohne externe Referenz gilt jeder Kontakt als Kandidat.

## Ergänzen

Neue ZIP lokal prüfen und nur die relevanten, von persönlichen Informationen bereinigten Messdateien nach measurements/vX.Y.Z/SITZUNG/ kopieren. Einen Ordner pro Lauf anlegen. Beobachtungen als eigene Datei gemäß Vorlage unter docs/tests/ dokumentieren. Bestehende Rohdaten unverändert lassen.

    python tools/measurements.py
    python tools/measurements.py --update > docs/tests/repeat.json
    git diff -- measurements/index.csv docs/tests/repeat.json

Der erste Aufruf meldet bei neuen oder geänderten Dateien eine Abweichung. Vor --update die Änderung prüfen. Der Replay liest RUN-Zeilen der Versionen 1.0.7 bis 1.0.9. Neue Formate explizit ergänzen. Messverzeichnis und aktualisierte Dokumentation gemeinsam committen.
