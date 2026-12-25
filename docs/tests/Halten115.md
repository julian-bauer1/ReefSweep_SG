# 1.0.15: Übergang zum Halte-Watchdog

## Befund aus 1.0.14 (25.12.2026)

| Lauf | Ergebnis |
|---|---|
| 10:06:56 | Abbruch bei Fahrt 1. SG = 0 bei Puls 1449, erlaubt 1280 bis 1620. Firmware meldete trotzdem ok=0. |
| 10:07:55 | 51/51 OK. 22 Gesamtwege 2933 bis 2946, Median 2942. 777 freie Messwerte, Minimum 32, keine 0. Erneute Referenz +59. |

Rohdaten: `measurements/v1.0.14/`.

## Hypothese (nicht bewiesen)

Ein beim Umschalten noch anstehender Schritt-Interrupt läuft nach dem Scharfschalten des Watchdogs. Die alte ISR schaltete bei jedem Interrupt mit `holding` sofort ENN ab. Dazu passt, dass im Fehllauf die Treiberprüfung nach der Fahrt nie erreicht wurde. Ob der ESP8266 den Interrupt trotz `timer1_disable()` vorhält, ist nicht belegt.

## Korrektur

- `arm_hold()` merkt sich Startzeit und Dauer in CPU-Takten.
- Die ISR schaltet ENN erst ab, wenn die Dauer (abzüglich höchstens 1 ms) wirklich vergangen ist.
- Ein früherer Interrupt wird gezählt und der Timer mit der **Restzeit neu gestartet**. Ein bloßes `return` genügt nicht: Der Core schaltet beim Einmal-Timer den Interrupt vor dem ISR-Aufruf ab, erst `timer1_write()` gibt ihn wieder frei.
- Die Dauer bleibt 3 s ab Scharfschalten (bzw. 100 ms in der Übergabe). Ein veralteter Interrupt verlängert sie nicht.

## Diagnose

Je Fahrt `DIAG early=<Anzahl> early_us=<Zeit> fault=<Ursache>`. Die erste Ursache gewinnt. `stage=` und die Treiberregister stehen wie bisher darunter.

`early>0` ohne Abbruch belegt, dass verfrühte Interrupts vorkommen. `early=0` widerlegt die Hypothese nicht.

Die Ursachennamen decken `sweep115` und `init115` ab. Die alten Befehle `trial`, `split`, `release` melden weiter wie bisher.

## Test

`bash scripts/run115.sh --centered`: 50 bestromte Referenzzyklen, danach 30 Treiberinitialisierungen mit abgeschaltetem Motor dazwischen. StallGuard unverändert, kein 64-Puls-Abzug.

Hosttests simulieren den veralteten Interrupt. Sie ersetzen keine Hardwaremessung.

[Ergebnis des Hardwarelaufs](Lauf115.md) vom 25.12.2026.
