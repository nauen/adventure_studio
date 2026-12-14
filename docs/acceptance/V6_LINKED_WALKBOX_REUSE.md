# Laufbereiche aus einem v6-Spielpaket übernehmen

Unter **Export → Ressourcen im Spielpaket** ein Paket prüfen, einen Raum
wählen und **Laufbereiche als Boxdatei herunterladen** verwenden. Die Datei
im bestehenden Laufbereichseditor prüfen und ausdrücklich übernehmen.
Sie enthält Geometrie, Routen, Perspektive und reservierte Box 0
desselben Raums. Der nachfolgend beschriebene leere Standardblock
ist die einzige Umwandlung.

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

## Laufbereiche ohne Perspektivkurve aus einem Spielpaket zurückholen

ScummC schreibt ohne ausdrücklich mitgeliefertes SCAL eine
[kurze leere Vorgabe](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L1566-L1574)
mit 20 Nullbytes. Das bisherige Studio hat deshalb selbst echte
Exporte mit festen Figurengrößen nicht als bearbeitbare Boxdatei
angeboten. BOXD und BOXM bleiben unverändert. Nur dieser genaue
Platzhalter wird bei der Entnahme als leere Tabelle mit vier
Perspektivplätzen gespeichert, und nur wenn kein Laufbereich einen
solchen Platz verwendet. Ein nicht leerer Kurzblock oder eine
referenzierte fehlende Kurve bleibt ein Fehler. Der ursprüngliche
SCAL-Block bleibt im Inspektor separat entnehmbar.

**Abnahme im Arbeitszweig:** Station 7 ohne Kurve aus einem echten
Studio-Export öffnen. Am Desktop und bei 430 px dieselbe Boxdatei
herunterladen. Im Raumeditor übernehmen, speichern, erneut öffnen
und exportieren. Die originalen BOXD-/BOXM-Bytes, die festen
Größen und die begehbaren Wege müssen erhalten bleiben. Der
neu ausgegebene leere SCAL-Block darf kompilerbedingt länger sein;
beide bisherigen Enden und der Kontrollspielstand bleiben Pflicht.
