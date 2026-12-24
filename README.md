# ReefSweep MINI V5 · SGbench 1.0.11

Versuchsstand für den trockenen 329°-Nockenprüfstand mit D1 mini, TMC2209 R110 und Direktantrieb mit 3200 Impulsen/U. Die Teststeuerung ist am Host simuliert. Zielbuild und Motorversuch stehen aus. Keine Pumpen- oder Gehäusefreigabe.

## Erster Lauf unter Windows

1. ZIP einschließlich .git in einen neuen Ordner entpacken. Git Bash im Ordner mit platformio.ini öffnen. PlatformIO CLI und Python mit pyserial werden benötigt. Seriellen Monitor schließen.
2. Bei getrennter Motorversorgung die Nocke auf die Mittelmarke stellen. Nur am befestigten, frei laufenden Prüfstand ohne Pumpe, Wasser oder Bremse testen. Mechanische Anschläge müssen vorhanden sein. Keine Berührung während der Bewegung. Versorgung unmittelbar abschaltbar halten.
3. Versorgung herstellen. COM9 dem tatsächlichen Port anpassen. Der Befehl überschreibt die Anwendung und startet anschließend automatisch den Test.

```bash
bash scripts/run111.sh --port COM9 --centered --cycles 5
```

Der Schalter bestätigt die vorher manuell eingestellte Mitte. Die Software kann sie nicht prüfen. Bei unerwarteter Bewegung oder anhaltendem Anschlag die Motorversorgung trennen. Strg+C fordert einen Abbruch an, der bei USB-Ausfall ausbleiben kann. Jede Fahrt besitzt ein Pulslimit.

Nach dem Lauf die Mittelmarke visuell prüfen und das Ergebnis zusammen mit logs/test111_*.zip aufbewahren. Auch abgebrochene Läufe sind relevant. Bei Abweichungen vor weiteren Versuchen die Ursache prüfen. [Versuchsplan und Befunde](docs/tests/Claude.md) · [Laborbuch](docs/README.md) · [GitHub](docs/Git.md)

## Ohne Motor

```bash
bash scripts/qa111.sh
bash scripts/build-flash.sh --build-only
```

Für die Hosttests werden Bash, GCC, G++ und Python 3 benötigt. Der zweite Befehl benötigt PlatformIO. Historische Skripte und Prüfberichte gelten nur für den passenden Tag. Der frühere 360°-Versuch bleibt unter v1.0.9 erhalten.
