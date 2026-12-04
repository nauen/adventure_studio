# Native Raum-TRNS-Einstellung im Studio

Eigenständige Phase-2-Fähigkeit, nicht mit dem fertigen
[Objekt-Hintergrundschlüssel](V6_OBJECT_BACKGROUND_KEY.md) verwechseln.
ScummC bietet beim Raumparameter `trans` einen nativen Index 0–255.
Die Oberfläche sollte ihn als **erweiterte Raummetadaten** benennen,
nicht als Option zum Durchscheinen des Raumhintergrunds.

## Was bereits nativ belegt ist

Im ursprünglichen Leuchtturm wurde in einer isolierten [Quellprobe](https://github.com/nauen/adventure_studio/actions/runs/47287176981/artifacts/15817249090)
ausschließlich das Raum-`trans` von 0 auf 18 gestellt. In der verlinkten
Ausgabe änderte sich genau das niedrige TRNS-Byte; Grafikdaten blieben
bytegleich. Sieben sichtbare RGB-Stichproben des Ufers und des Himmels
waren in unverändertem ScummVM exakt gleich. Die gewöhnlichen deckenden
ScummC-Streifen schalten an keiner Stelle auf einen transparenten Codec
um. Das sagt nichts über importierte native Grafik mit tatsächlich
transparenter Kodierung aus.

## Abgenommener Studio-Pfad

- Raum wählen, optionalen Index prüfen und explizit übernehmen. Leeres
  Feld bedeutet Compilerstandard; ausdrücklich gesetzte 0 bleibt im
  Projekt unterscheidbar, auch wenn der Compiler dieselben Bytes schreibt.
- Indizes außerhalb 0–255 werden gemeldet, nicht gerundet oder
  gekappt. Weiterhin gültig ist ein Index, der gerade in keinem Pixel
  verwendet wird. Keine Änderung von Raum- oder Objektbild, Palette,
  begehbaren Flächen, Masken oder Verben.
- Der optionale Wert bleibt beim Speichern, erneuten Öffnen und bei
  Story-Zusammensetzung erhalten. Alte unveränderte Projekte bleiben
  kanonisch bytegleich.
- Exakt den vorhandenen Leuchtturm im regulären Browser öffnen, den
  Hafenindex 18 prüfen, speichern, frisch öffnen und exportieren.
  Das eingestellte Byte über die native Raumressource prüfen. Erwartet
  ist **keine Transparenz** auf den gewöhnlichen deckenden Bildern.
  Der bisherige Spielweg einschließlich beider Endläufe bleibt unverändert.

Der Hilfsbaustein prüft nur Eingabe, Compilerdeklaration und den bereits
belegten Classic-v6-Chunk. Der reguläre Studio-Autorenpfad steht damit
noch nicht zur Verfügung.

Die vorbereitete Rundlaufprüfung trennt `None`, explizite 0, 18 und
255, vergleicht den übrigen Modellinhalt byteunabhängig und verlangt
bei Nicht-Standard genau eine zusätzliche SCC-Deklaration. Sie wird
erst angeschlossen, wenn der neue optionale Raumwert auch tatsächlich
im Projektmodell und im Export verfügbar ist.

[Browser- und Originalspielnachweis](https://github.com/nauen/adventure_studio/actions/runs/47289633911/artifacts/15819048503): Vorschau, Anwendung, Speicherung und frisches Wiederöffnen bestätigten die neue Einstellung. Der exakte Export ändert nur TRNS-Byte 13170 von 0 auf 18. Beide bisherigen Endläufe beenden sich in unverändertem ScummVM mit Code 0. Das ist kein Nachweis für transparent kodierte Hintergründe.
