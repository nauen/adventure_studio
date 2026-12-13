# Spielübersetzungen im normalen Studio bearbeiten

**In Arbeit.** Ein bereits gespeicherter Sprachkatalog ist exportierbar,
aber derzeit werden neue Übersetzungen für gewöhnliche Story-Texte in
einer externen JSON-Datei nachgetragen. Der normale Arbeitsweg soll beim
Story-/Sprachbereich anfangen und in demselben gespeicherten Studio-Projekt
enden. Keine Änderung der ScummC-Toolchain oder der Übersetzungsdateiformate.

- Eine bestehende Übersetzung öffnen oder Quell- und Zielsprachen für einen
  neuen Katalog wählen. Aus der aktuellen Story und dem zu exportierenden
  nativen Projekt die sichtbaren Texte mit vorhandenen stabilen IDs sammeln.
  Einträge nach Raum und Art finden; der unveränderte Originaltext steht
  neben den Übersetzungen. IDs sind keine Eingabe für Autoren.
- Fehlende Texte, geänderten Ausgangstext und entfallene Einträge
  unterscheiden. Übersetzungen nicht unbemerkt löschen oder aus der alten
  Story als neu übertragen. Beim Bearbeiten einer Zeile alle aktiven
  Zielsprachen anzeigen. Nur geänderte, vollständig ausgefüllte Zeilen in
  den Katalog übernehmen. Unbearbeitete Zeilen dürfen im Projekt fehlen.
  Der Export akzeptiert aber weiterhin nur einen vollständigen Katalog.
- Den vorhandenen v2-Projekt-Roundtrip und den normalen Sprachexport
  wiederverwenden. Vorhandene importierte Kataloge und Übersetzungen der
  anderen Story-Texte bleiben beim Speichern einer Zeile erhalten. Die
  bereits unterstützten bis zu 16 Sprachen sind kein Grund für eine
  niedrigere Editorgrenze. Aktive Sprachliste eines vorhandenen Katalogs
  erweitern bleibt ein eigener Schritt, weil unvollständige Zeilen nicht
  in das bestehende Katalogformat passen.

## Nachweis

Im Leuchtturm zwei bestehende Sprachen öffnen, eine Übersetzung eines
Objektnamens und eine Objektbeschreibung ändern, speichern und ohne separate
Katalogdatei wieder öffnen. Am Desktop und bei 430 px bytegleich
exportieren. Im gleichen unveränderten ScummVM-Spiel beide Sprachen
umschalten: die bearbeiteten deutschen Texte sind im verlinkten Spiel vorhanden, während zugeordnete
Aufnahmen, beide Enden und gespeicherter Sprachzustand bleiben erhalten.
Separat prüfen, dass ein neu begonnener unvollständiger Katalog im
Projekt gespeichert werden kann, der Export ihn aber nicht als vollständig
behandelt.
