# V6-Autorenweg: Palettenplätze tauschen und Paletten zusammenfügen

Unter **Visueller Raumeditor → Indizierte Bildpaletten bearbeiten**
kann ein Autor zwei Plätze in einem indizierten Bild tauschen oder
die Paletten mehrerer Bilder in ihrer Dateireihenfolge verbinden.
Er kann eines der Bilder als Bildquelle wählen und das Ergebnis
als indiziertes BMP herunterladen. Doppelte RGB-Einträge werden
nicht zusammengelegt; die sichtbaren Farben bleiben erhalten.
Die Originalbilder und das Studio-Projekt werden nicht geändert.

Das ist das Verhalten von [ScummC imgremap](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/imgremap.c#L60-L94)
und [palcat](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/palcat.c#L56-L103).
Für diese BMP-Ausgabe werden nur deckende, indizierte Eingaben
akzeptiert. 256 ist die Platzgrenze einer 8-Bit-Palette. Die
Palette eines bereits gespeicherten Spielraums wird dadurch nicht
stillschweigend ersetzt. Die Batch-Ausgabe mehrerer Bildtausche
in einem Aufruf ist hier nicht abgenommen.

[Im realen Chrome-Studio abgenommen](https://github.com/nauen/adventure_studio/actions/runs/47235854392/artifacts/15788607453): beide heruntergeladenen BMPs enthalten dieselben RGB-Palettenplätze und Pixelindizes wie die Originalwerkzeuge. Gewählte zweite Bildquelle, doppelte RGB-Farbe, zurückgewiesener Index, unveränderte Eingaben und unverändertes Leuchtturm-Projekt sind geprüft.

## Den gleichen Tausch auf mehrere Grafiken anwenden

Im normalen Raumwerkzeug mehrere indizierte Dateien auswählen und
die beiden Palettenplätze einmal tauschen. Mehrere Bilder werden als
ZIP mit je einem BMP heruntergeladen. Auch gleichnamige Bilder
bleiben getrennt. Für eine Datei bleibt der Download ein einzelnes BMP.

[Desktop und 430 px](https://github.com/nauen/adventure_studio/actions/runs/48881477153/artifacts/16570523941): Zwei getrennte Bilder im Leuchtturm geöffnet
und gemeinsam verarbeitet. Jedes Ergebnis hat dieselbe RGB-Palette und
dieselben Pixelindizes wie das entsprechende BMP des gepinnten imgremap.
Desktop und Handy lieferten dasselbe ZIP; Quelldateien und Projekt
blieben unverändert. Ein ungültiges Bild liefert eine Fehlermeldung
mit seinem Namen statt eines unvollständigen Archivs.
GIF-Eingaben sind in diesem Nachweis nicht erfasst.
