# Die steuerbare Figur im laufenden Spiel wechseln

Im normalen Interaktionsablauf „Spielfigur wechseln“ auswählen. Die neue
Figur kann bereits im selben oder in einem anderen Raum sein. Der native
Kamerafolgemodus wechselt bei Bedarf den Raum; die Figur verbleibt an ihrem
bereits bestehenden Ort statt am allgemeinen Raumeingang. Ihr tatsächliches
eigenes Inventar wird angezeigt und benutzt. Über „Ursprüngliche Spielfigur“
lässt sich die erste Figur mit ihrem eigenen Inventar wieder steuern.

Der Wechsel ist der letzte Schritt eines Interaktionsablaufs, weil ein
Raumwechsel das bisherige lokale Skript beendet. Vorherige Aktionen und
Szenenfreigaben sind bereits abgeschlossen. Ohne Wechselaktionen bleibt
der bisherige Export unverändert.

## Abnahmeplan

- In Station 7 das Statuspult für den Wechsel zur Pilotin und das Fensterpult
  für den Rückwechsel einrichten. Desktop speichern und bei 430 px frisch
  öffnen; beide normalen Exporte müssen bytegleich sein.
- Ursprüngliche Spielfigur nimmt im Technikgang das Relais auf. Dann zur
  Pilotin in die Luftschleuse wechseln. Ihr Inventar ist leer; sie steht an
  ihrer ursprünglichen Stelle und läuft mit gewöhnlichem Mausklick. Beim
  Rückwechsel ist das Relais weiterhin bei der ursprünglichen Spielfigur.
- Beide bisherigen Enden und Kontrollspielstand in unverändertem ScummVM
  mit demselben normalen Export. Keine Umverteilung der Inventarobjekte.

Quellen für den nativen Vertrag: ScummC `examples/road/common.scc`
(`VAR_EGO` für Eingabe und Interaktionen), ScummVM v2.9.0
`engines/scumm/camera.cpp` (`setCameraFollows` startet den Raum der
Figur bei Bedarf und aktualisiert das Inventar).

## Nachweis im regulären Studio

[Browser, Archive und ScummVM-Berichte](https://github.com/nauen/adventure_studio/actions/runs/48650680690/artifacts/16458817400).
Desktop (1440 px) und frisch geöffnetes Handy (430 px) exportierten bytegleich
(SHA-256 `eb10059f02d03770eb18efeb2eaca98b6be9e1fc2b5f7080911434e52bcfc67b`).
In unverändertem ScummVM übernahm die Pilotin in der Luftschleuse an ihrer
vorhandenen Position (sichtbares X 106,25) und lief nach einem normalen Klick
bis X 169,25. Ihr Inventar zeigte kein Relais; nach der Rückkehr zur
ursprünglichen Spielfigur im Technikgang erschien das Relais wieder.
Beide ursprünglichen Enden und der Kontrollspielstand bleiben erhalten.
Speichern/Laden während die Pilotin aktiv ist wurde nicht separat nachgewiesen.

Ergänzung: [Nach dem Laden dieselbe Figur weitersteuern](V6_PLAYER_CHECKPOINT_PLAN.md#nachweis-im-regulären-studio).
