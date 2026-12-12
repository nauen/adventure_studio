# Laufbereiche aus einem v6-Spielpaket übernehmen

Unter **Export → Ressourcen im Spielpaket** ein Paket prüfen, einen Raum
wählen und **Laufbereiche als Boxdatei herunterladen** verwenden. Die Datei
im bestehenden Laufbereichseditor prüfen und ausdrücklich übernehmen.
Sie enthält die ursprünglichen BOXD-, BOXM- und SCAL-Blöcke desselben
Raums einschließlich Routen, Perspektive und reservierter Box 0.

[Studio-Nachweis am Desktop und bei 430 px](https://github.com/nauen/adventure_studio/actions/runs/48908020417/artifacts/16587760912): Für „Service“ in
Station 7 blieben Download, Import und erneuter Download dieselben
106 Bytes (`99a41396bfb1004931a0bf514399c0f65edd9d5aeea07daf8790bf1d8fcd1138`).
Der Raumwechsel verwirft den bisherigen Download. Die neu gespeicherten
Spieldateien `.000` und `.001` sind bytegleich zum selben Projekt ohne
Wiederimport. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48908530035/artifacts/16588066618) prüfte genau diesen
Studio-Export mit regulärem Laufweg, beiden Enden und Kontrollspielstand.

Doppelte, fehlende oder nicht gemeinsam importierbare Begleitblöcke werden
nicht mit anderen Räumen gemischt. Der leere
[ScummC-Standardblock](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L1566-L1574)
enthält 20 statt 32 Perspektiv-Nutzbytes. Der Editor meldet dies und lässt
die Originalblöcke einzeln entnehmen, statt Perspektivdaten zu ergänzen oder
vorhandene Geometrie zu überschreiben. Andere Austauschvarianten sind mit
diesem Nachweis nicht abgenommen.
