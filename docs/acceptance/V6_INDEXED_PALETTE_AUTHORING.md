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

## Vorbereitung: Den gleichen Tausch auf mehrere Grafiken anwenden

Der gepinnte imgremap-Befehl verarbeitet mehrere getrennte Eingabebilder
mit denselben beiden Palettenplätzen. Nicht jedes Kostümbild oder
Objektbild einzeln öffnen und nicht die Paletten zusammenfügen. Im
vorhandenen Raumwerkzeug mehrere indizierte Dateien auswählen und den
Tausch einmal ausführen. Bei mehreren Bildern liefert es ein ZIP mit
je einem BMP und eindeutigen Dateinamen; eine einzelne Datei bleibt
ein einzelnes BMP. Die Originale und das Projekt bleiben unverändert.

Der lokale Test bestätigt unabhängige Paletten und Pixeldaten, stabile
ZIP-Dateinamen auch für gleiche Bildnamen, und eine konkrete
Fehlermeldung statt Teilausgabe bei einem ungültigen Bild.
Der nächste Browser-Test vergleicht jedes ausgegebene BMP mit der
Mehrdatei-Ausgabe des gepinnten imgremap. Desktop und Handy sollen
dasselbe Archiv liefern; kein Spieltest nötig für diesen
eigenständigen Konvertierungsweg.
