# Professor: Änderungen vor der Übernahme verstehen

**Vorbereitung zur Abnahme 4-KI und 4-PLAY, keine Abnahme.** Kleine
Probe am bestehenden Professor-Spiel. Die Assistentin beantwortet die
Frage zum Labor nur, wenn der Spieler das vorhandene Notizbuch besitzt.
Das Projekt behält Figuren, Kostüme, Bilder und bisherige Lösungswege.

1. Im normalen Reiter „KI-Story-Regie“ den Wunsch eingeben. Die
   Vorschau nennt die Figur, den Gegenstand, die neue Auswahl im Dialog
   und die genaue Dialogzeile. Ein Download aus dieser Vorschau muss
   weiterhin exakt den unveränderten kombinierten Stand enthalten.
2. Eine Dialogzeile berichtigen oder den Vorschlag ablehnen können.
   Erst nach neuer Vorschau bewusst übernehmen. Beim Übernehmen erneut
   den aktuellen gemeinsamen Stand prüfen, nicht nur den Story-Löser.
3. Negativprobe: „Entferne das Foto.“ Der Story-Löser findet noch einen
   anderen Weg, aber das aus dem Studio stammende Use-Rätsel der Zeugin
   wird beschädigt. Keine übernehmbare Vorschau erzeugen. Einen vorher
   noch offenen Vorschlag nicht als den gerade geprüften anzeigen.
4. Übernommenes Projekt speichern, neu öffnen und regulär exportieren.
   Stock ScummVM zeigt dieselbe Auswahl nur mit Notizbuch. Die
   bisherige Foto- und Archivroute samt Enden bleiben spielbar.

Im Browser ersetzt eine deterministische Antwort nur den externen
Anbieter. Die reguläre Oberfläche, Speicherdatei und der native Export
werden nicht ausgetauscht. Keine Schlüssel oder externen Inhalte für
die Abnahme.

## Verifizierter Teilablauf auf dem Vorbereitungszweig

[Normaler Chrome-Ablauf](https://github.com/nauen/adventure_studio/actions/runs/47675681609/artifacts/15998192621):
Vorschau nennt Assistentin, Notizbuch, Antwort und genauen Text; der Autor
verwirft einen Vorschlag, holt ihn neu ein und korrigiert die Dialogzeile.
Der Download der Vorschau ist weiter exakt das alte Projekt. Erst nach
Prüfung und Übernahme ist die korrigierte Zeile im frisch geöffneten
Projekt und im normalen Spiel-Export enthalten. Die Entfernung des Fotos
bleibt nicht übernehmbar, weil sie eine vorhandene native Rätselbindung
beschädigt.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47675902880/artifacts/15999580102)
prüft genau diesen Download (ZIP-SHA-256
`51605de7b3a138661e67c523bd7f3d66357965091017ab63a4f8635e3679a44c`).
Die neue Antwort ist ohne Notizbuch nicht auswählbar, mit Notizbuch
sichtbar (240 Pixel) und zeigt eine eigene Frage und Antwort. Das
Notizbuch bleibt im Inventar. Beide bisher geprüften Ausgänge
(durchgehend und mit Speicherstand) enden erfolgreich.

Dieser Nachweis betrifft die Dialogbearbeitung in der Vorschau mit
festem Anbietertest, nicht die gesamte KI-Produktphase. Weitere
Ressourcenarten, Produktionsanbindung des Anbieters und Integration
nach den vorherigen Pflichtabnahmen bleiben separat.

### Erneuter Chrome-Nachweis nach Integration der Phase-2-Platzierung (#711)

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47710635308/artifacts/16013146263)
prüft auf dem Vorbereitungszweig erneut Verwerfen, Übernehmen, Öffnen und Exportieren.
Gespeicherte Projektdatei und Spiel-ZIP sind bytegleich zum oben geprüften Export;
beide Spieldateien stimmen direkt mit den Dateien des ScummVM-Artefakts überein.
Dieser Lauf ist keine zusätzliche Pflichtabnahme und bleibt außerhalb von main.
