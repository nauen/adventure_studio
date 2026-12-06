# Leuchtturm: Ein Spielpaket ohne Projektdateien herunterladen

**Vorbereitung zur Distribution, kein Release.** Der reguläre
SCUMM-Export behält standardmäßig das bisherige Entwicklungsarchiv.
Mit „Nur Spieldateien (ohne Projektdateien)“ lädt er separat ein
`adventure-spiel.zip` für Spieler herunter.

- Dasselbe gespeicherte Leuchtturm-Projekt im normalen Browser öffnen.
  Beide Exportarten und eine Wiederholung des Spielerpakets aus
  einem frischen Start laden.
- Spielerpaket: zwei native Dateien, nur bei vorhandenem Sprachaudio
  zusätzlich die SOU-Datei und ein kurzer Start-/Profilhinweis.
  Keine Projektdateien oder Prüfmetadaten. Die nativen Dateien sind
  gegenüber dem Entwicklungsarchiv unverändert. Zwei unabhängige
  Spielerdownloads müssen bytegleich sein.
- Stock ScummVM läuft ausschließlich aus dem Verzeichnis mit
  Spielerdateien; die Testdaten bleiben außerhalb. Beide bisherigen
  Enden und die Weiterfahrt nach nativem Laden prüfen.
- Der Test veröffentlicht nichts und ersetzt keine finale Distribution,
  Grafik-/Audiofreigabe oder dauerhafte Spielkennung.

## Verifizierter Teilablauf auf dem Vorbereitungszweig

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47676980069/artifacts/15998842952)
exportiert Leuchtturm zweimal als Spielerpaket mit identischen Bytes.
Der separate Entwicklungsdownload enthält weiterhin die Projektdaten;
beide nativen Dateien sind in den beiden Exportarten identisch.

[Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47676980069/artifacts/15999605940)
spielt exakt die nativen Dateien aus einem Verzeichnis ohne Studio- oder
Projektdateien und bestätigt den durchgehenden und geladenen Endlauf.
Spieler-ZIP SHA-256: `6eb44b370d87665e30ebc799b7caba35d3f637247005e4785536cb57bd473943`.

Das Paket ist nicht veröffentlicht. Der Nachweis ersetzt weder die
endgültige Spielkennung noch einen Distributions- oder Release-Nachweis.
