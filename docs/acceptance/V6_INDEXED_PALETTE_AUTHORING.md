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

Abnahmekriterium: Die beiden im laufenden Chrome-Studio geladenen
Ergebnisdateien enthalten exakt dieselben RGB-Palettenplätze
und Pixelindizes wie die Originalwerkzeuge. Einschließlich einer
gewählten zweiten Bildquelle, einer doppelten RGB-Farbe, eines
zurückgewiesenen Index und des unveränderten Leuchtturm-Projekts.
