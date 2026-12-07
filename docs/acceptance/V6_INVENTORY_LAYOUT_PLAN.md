# Leuchtturm: Inventarraster an das Spiel anpassen

Im normalen Tab **Gegenstände → Inventarraster im Spiel** Spalten und
Zeilen ändern, die sichtbaren Plätze in der Vorschau prüfen und das
Raster übernehmen. Bestehende Projekte behalten ihr 4×2-Raster. Die
Rastergröße begrenzt nur die sichtbare Seite, nicht den Inventarbestand.

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47734888456/artifacts/16023527246) änderte im vorhandenen Leuchtturm das Raster von 4×2 auf
2×2. Das Studio speicherte das Projekt, öffnete es mobil und am Desktop
und exportierte es anschließend. Ein Vergleich der Projektdateien
bestätigte, dass nur das Inventarraster geändert wurde.

Unverändertes ScummVM spielte die bytegleichen Exporte
[mit Standardraster](https://github.com/nauen/adventure_studio/actions/runs/47734888456/artifacts/16024145209) und [mit kompaktem Raster](https://github.com/nauen/adventure_studio/actions/runs/47734888456/artifacts/16022494626)
bis zum bisherigen Ende. In beiden Durchläufen funktionierten das
Kombinationsrätsel, Speichern, Laden und Weiterspielen bis zum Ende.
Die [separate Inventarprobe](https://github.com/nauen/adventure_studio/actions/runs/47734888456/artifacts/16022619116) zeigt neun Gegenstände auf drei
Seiten (4, 4, 1). Beim Zurückblättern erscheint die erste Seite genau wie
zuvor; der Klick auf das neunte Symbol benutzt den neunten Gegenstand
am passenden Schloss.

Die klassische Oberfläche reserviert 160×40 Pixel für Zellen von
40×20 Pixeln einschließlich Abstand. Damit passen 1–4 Spalten und
1–2 Zeilen in dieses Layout. Das ist keine SCUMM-v6-Grenze. Frei
platzierbare Bedienelemente, andere Icon-Größen und weitere
Eingabeprofile sind hier nicht nachgewiesen; O09 bleibt teilbelegt.
