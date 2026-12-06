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
