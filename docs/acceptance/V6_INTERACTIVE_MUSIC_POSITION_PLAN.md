# Station 7: Laufende Musik in einer anderen Passage fortsetzen

Im regulären Interaktionseditor kann eine bereits laufende zugewiesene
MIDI-Raummusik direkt zu einem musikalischen Schlag wechseln. **Musik zu
Schlag springen** verwendet `imPlayerJump`. **Musik bei Schlag fortsetzen**
verwendet `imPlayerScan` und stellt am Ziel noch gehaltene Noten wieder her.
Es wird keine zweite Musik gestartet. Beim Überspringen wird nur der letzte
noch ausstehende Wechsel nachgeholt; ein späterer ausdrücklicher Musikstopp
bleibt maßgeblich.

## Nachweis vom 05.12.2026

- [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47524100034/artifacts/15934648122)
  öffnete das vorhandene Station-Projekt, importierte eine MIDI-Partitur,
  legte in Control beide Aktionen bei Schlag 19 an, speicherte das Projekt,
  öffnete es neu und verlinkte das ZIP direkt im Studio. Geprüfter
  Produktstand: `ceb99efeea1c731c323b17a292e41e2758c91b9d`.
- [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47524100034/artifacts/15935985130)
  spielte bytegenau diese beiden Spieldateien. In der Kontrollpartitur gibt
  es an Schlag 19 keinen Note-on-Befehl. Nach dem direkten Sprung ist die
  an dieser Stelle gehaltene Note praktisch stumm. Nach Fortsetzen und
  frühem beziehungsweise spätem Escape liegt sie bei rund 72–73 % des
  Kontrollpegels. Ein späterer Ton folgt ab der tatsächlich sichtbaren
  Aktion nach 3,05–3,35 Sekunden. Spätes Escape löst keinen zweiten
  Sprung aus. Beide bisherigen Endläufe bestanden.
- Eine früher gemessene Zeit ab Mausklick war nicht aussagekräftig. Die
  neue Probe beobachtet zusätzlich eine sichtbare Statusfarbe genau an
  der ausgeführten Aktion. Der Browsertest schützt auch gegen das
  Zurücksetzen des bereits eingegebenen Zielschlags (beobachtet: 19 → 1).

**Geprüfter Umfang:** Classic v6, aktive zugewiesene Raummusik, einspurige
MIDI-Datei und ganze Schläge. Andere Spuren, Teil-Schläge, weitere
Geräteprofile und separat adressierbare, parallel laufende Musik sind
nicht abgenommen. Der Nachweis ist keine Gesamtabnahme von 2-V6 oder ST06.
