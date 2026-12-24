# Hardware und Einbau

SGbench verwendet laut src/board/board_profile.h den Wemos D1 mini ESP8266 mit STEP D5, DIR D6, ENN D7, UART RX D1 und TX D2 über 1 kΩ zum gemeinsamen PDN_UART-Knoten. 19200 Baud, Adresse 0. TMC2209 mit 0,11 Ω Messwiderständen vorausgesetzt. VM 12 V, VIO 3,3 V, MP1584 auf 5 V eingestellt. Vor Inbetriebnahme Modulorientierung und tatsächliche Widerstände prüfen. Die gemessenen Wicklungspaare SL3.3–4 und SL3.5–6 lagen bei etwa 8,2 Ω statt der erwarteten 4,8 Ω. Keine belastbare Kraftableitung aus dem ursprünglichen Datenblatt.

## Offene Änderung HW-01 · USB nach oben

Anforderung: USB-Stecker des Wemos soll bei eingebauter Platine in der Wanne von oben zugänglich sein. Aktueller Aufbau verdeckt den Zugang. Erst Firmware-Debugging mit eingebauter Elektronik, anschließend Montage schließen.

1. Bezug „oben“ an der eingebauten Wanne markieren. Träger, Kabelabgang und freie Höhe mit eingestecktem USB-Stecker prüfen.
2. Bevorzugt die Orientierung der gesamten Trägerbaugruppe prüfen. Wenn nur das Wemos-Footprint gedreht wird, Anschlussnetze neu zuordnen und neu routen. Niemals den Wemos im vorhandenen Sockel um 180° verdreht einschalten.
3. Antennenfreiraum, MP1584-Polarität, Kühlkörper, Motor- und 12-V-Stecker, Führung und Biegeradius kontrollieren. Keine neue ungedichtete Öffnung vorsehen.
4. Vor Freigabe mechanische Passprobe, Durchgangsprüfung, Versorgung und Rückspeisung prüfen, dann Flashen und seriellen Monitor im montierten Zustand testen.

Status offen. Keine Gehäuse-, Schaltplan- oder Gerberänderung in diesem Firmware-Repo.
