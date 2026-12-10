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
