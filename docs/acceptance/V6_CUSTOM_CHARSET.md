# Eigene v6-Schrift: offene Autorenabnahme

Studio zeigt die Vorschau eigenständiger ScummC-CHAR-Dateien; die Zuweisung folgt dem [eigenen Abnahmevertrag](V6_CUSTOM_CHARSET_ASSIGNMENT.md). Die Struktur folgt
[ScummC char](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/char.c#L470-L568);
die Positionsbytes sind im
[ScummVM-Renderer](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/charset.cpp#L1294-L1315)
vorzeichenbehaftet.

Zur Strukturprüfung wurden drei CHAR-Blöcke aus dem
[Browserexport des Leuchtturms](https://github.com/nauen/adventure_studio/actions/runs/47209923848/artifacts/15776323362)
gelesen: 2 Bit pro Pixel, Höhe 10/16/10 und 255/256/255 Zeichenslots.
Dieser Quellnachweis ist unabhängig vom dort fehlgeschlagenen
Raumwechseltest und belegt weder eigene Font-Zuweisung noch Textlesbarkeit.

Die Vorschau gleicht erforderliche Bytepositionen mit den vorhandenen
Glyphen ab. ASCII benutzt seine festen Positionen. Eine fremde CHAR-Datei
beweist allein nicht, dass ihr Slot 128 ein „ä“ enthält; eine explizite
Zuordnung ist nötig. Eine leere nicht druckende Glyphe zählt nicht als
sprechender Buchstabe. Fehlende, leere und falsch zugeordnete Glyphen sind
getrennte Hinweise.

**Belegt:** [Chrome und ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47222137886/artifacts/15781208404) zeigen die zugewiesene Schrift im Leuchtturm-Dialog. Konvertierungen aus BMP, Freetype und NUT sowie alle Ausgabeoptionen bleiben eigenständig im Quellabgleich.
