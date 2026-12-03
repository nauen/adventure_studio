# SCUMM v6: Schrift als indizierte BMP-Tafel exportieren

Autoren wählen eine bereits vorhandene ScummC-CHAR-Datei aus,
stellen Breite, Zeichenabstand und optional die Palettengröße ein,
sehen die Glyphentafel im Studio und laden ein tatsächlich indiziertes
BMP herunter. Auch unvollständige Schriften lassen sich exportieren.
Es wird niemals eine Spielschrift zugewiesen oder ein Projekt verändert.

Dieser Autorenweg deckt die Bitmap-Ausgabe von `char -ichar -obmp`
ab. Er erhält die Glyphen-Palettenindizes und Byte-Slot-Positionen.
Bei knapper letzter Reihe und negativen Glyphenpositionen reserviert
er den nötigen Platz vor dem Schreiben. Die sichtbaren RGB-Farben
sind eine Bearbeitungspalette, nicht die Raumfarben eines Spiels.

[ScummC-Original und Optionen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools/char.xml)
· [Zeilen und Platzierung im Original](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/char.c#L392-L469)

Die Tafel ist kein pixelidentisches Duplikat der ursprünglichen
Datei und ersetzt die CHAR nicht als Speicherformat für Fontmetriken.
Beim Reimport wird die Position einer Glyphe anhand der gezeichneten
Rahmen interpretiert; eine lückenlose Wiederherstellung von
automatischen Metriken oder Slot-Lücken aus nur einem BMP wird hier
nicht versprochen. Die Original-CHAR bleibt unverändert.

[Im regulären Chrome-Studio abgenommen](https://github.com/nauen/adventure_studio/actions/runs/47231302570/artifacts/15787385880): CHAR mit negativem Bearing und gesetzten Slots 0 und 255 exportiert. Pixelwerte und Position aus dem indizierten 144×144-BMP nachgemessen, Download am schmalen Viewport erreichbar, zu schmale Ausgabe ohne Alt-Download abgewiesen, gespeichertes Leuchtturm-Projekt unverändert.
