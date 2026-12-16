# Laufbereiche aus einem v6-Spielpaket übernehmen

Unter **Export → Ressourcen im Spielpaket** ein Paket prüfen, einen Raum
wählen und **Laufbereiche als Boxdatei herunterladen** verwenden. Die Datei
im bestehenden Laufbereichseditor prüfen und ausdrücklich übernehmen.
Sie enthält Geometrie, Routen, Perspektive und reservierte Box 0
desselben Raums unverändert.

[Studio-Nachweis am Desktop und bei 430 px](https://github.com/nauen/adventure_studio/actions/runs/48908020417/artifacts/16587760912): Für „Service“ in
Station 7 blieben Download, Import und erneuter Download dieselben
106 Bytes (`99a41396bfb1004931a0bf514399c0f65edd9d5aeea07daf8790bf1d8fcd1138`).
Der Raumwechsel verwirft den bisherigen Download. Die neu gespeicherten
Spieldateien `.000` und `.001` sind bytegleich zum selben Projekt ohne
Wiederimport. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48908530035/artifacts/16588066618) prüfte genau diesen
Studio-Export mit regulärem Laufweg, beiden Enden und Kontrollspielstand.

Doppelte, fehlende oder nicht gemeinsam importierbare Begleitblöcke werden
nicht mit anderen Räumen gemischt. Der ursprüngliche Nachweis für
„Service“ betrifft die vollständige Tabelle, nicht den kurzen Standardblock.

## Räume ohne angelegte Laufbereiche

[ScummC v6 schreibt ohne Laufbereichsdaten einen Platzhalter](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L1529-L1574).
Er ist keine begehbare Fläche. Würde Studio ihn importieren, beschränkte
es die Bewegungsfreiheit auf einen winzigen Bereich. Der Inspektor
erkennt die drei exakten Platzhalterblöcke zusammen und bietet keine
bearbeitbare Boxdatei an. BOXD, BOXM und SCAL bleiben einzeln entnehmbar.
Eine tatsächlich mitgelieferte Geometrie in der gleichen Größe mit
vollständigem SCAL bleibt importierbar. Ein unvollständiges SCAL für
andere Geometrien wird nicht geraten oder stillschweigend verlängert.

[Nachweis im regulären Studio](https://github.com/nauen/adventure_studio/actions/runs/49364005183/artifacts/16797840449): In Station 7 meldeten Desktop und 430-px-Ansicht für „Airlock“ den Platzhalter. Für „Service“ waren Download, Import, Speichern und Wiederöffnen möglich. Beide neuen Spielpakete sind bytegleich; die nativen `.000` und `.001` entsprechen exakt dem [bereits in unverändertem ScummVM gespielten Paket](https://github.com/nauen/adventure_studio/actions/runs/49345194723/artifacts/16786053960), einschließlich beider Enden und des Kontrollspielstands. 29 gezielte Tests bestanden.
