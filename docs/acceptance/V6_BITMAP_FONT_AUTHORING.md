# Offener Autorenweg: gezeichnete BMP-Glyphen nach SCUMM v6

Der vorhandene native CHAR-Import ist abgenommen. Hier geht es um die
ursprüngliche ScummC-Option `char -ibmp`: Eine indizierte Zeichentabelle
mit Führungsfarbe aus der letzten Palettenposition wird ab einem
wählbaren Byte-Slot (0–255) eingelesen. Nur einzelne Sonderglyphen
vorzubereiten bleibt möglich; das ist keine vollständige Spielschrift.
Erst eine spätere Zuweisung als vollständige Projektschrift benötigt
die bisherige Abdeckung der tatsächlich verwendeten Glyphen.

Vor dem nativen Tool wird die gleiche Rahmengeometrie gelesen. Der
Compiler erhält ein einfaches unkomprimiertes 8-Bit-BMP mit den
ursprünglichen Palettenindizes; auch eine ungerade 4-Bit-Bildbreite
kann so verlustfrei normalisiert werden. Der letzte Slot, Rastermaße
und jedes indizierte Pixel müssen im geschriebenen CHAR übereinstimmen.
Paletten mit 6–9 Farben erzeugen im gepinnten ScummC eine nicht
schreibbare 3-Bit-CHAR-Tiefe; RLE- und GIF-Eingaben liegen außerhalb
dieses ersten überprüfbaren Autorenpfads.

[Versionsgebundener Bitmap-Leser](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_img.c#L144-L278)
· [Rahmen und Startslot](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/char.c#L250-L328)

Offen: tatsächlichen nativen Konverter mit einer gezeichneten kleinen
Glyphentabelle und generischem Studio-Upload durchtesten; Pixel und
Positionen der beiden Sonderglyphen im Ergebnis nachweisen, ohne
manuelle Reparatur oder Zuweisung einer unvollständigen Spielschrift.
Konverter-Teilfunktionen und native Spielschrift-Zuweisung werden
separat abgenommen.

[Originaler CHAR-Konverter](https://github.com/nauen/adventure_studio/actions/runs/47226379358/artifacts/15783394256): zwei gezeichnete Glyphen wurden bei Startslot 33, 128 und 254 pixelgenau übernommen. Der vorbereitete Studio-Dialog zeigt die tatsächlichen Slotnummern und bietet das echte CHAR zum Download an. Seine Einbindung und der reale Browser-Durchlauf bleiben offen.
