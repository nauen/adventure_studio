# V6-Autorenweg: indizierte Sprite-Bögen in BMP-Kacheln zerlegen

Im visuellen Raumeditor können Künstler Bildbögen in ihrer Dateireihenfolge
in einzelne indizierte BMPs zerlegen, die erste Kachel ansehen und das ZIP
herunterladen. Breite, Höhe, Dateibasis und eine auf Dateinamen beschränkte
Vorlage sind wählbar. Die Nummerierung läuft je Zeile ab 0 über alle Bögen
weiter; jeder Bogen behält seine Pixelindizes und Farbtabelle. Die
Kostüm-/Animationsfunktion für direkt zugewiesene Frames bleibt getrennt.

Bei nicht teilbaren Abmessungen entscheidet der Autor zwischen kleineren
Randkacheln, Auffüllen mit vorhandenem Index und nur vollen Kacheln.
Die Originaldateien und das Studio-Projekt werden nicht geändert.
Die frühere Obergrenze für Rastermaße, Namensvorlagen und ihre
Nummernbreite wurde entfernt. Beim Zuschneiden dürfen die Rastermaße
größer als der Bogen sein. Die echten ZIP-Feldgrößen bleiben: Ein
einfacher Dateiname kann bis zu 65.535 UTF-8-Bytes belegen. Das
Dateisystem beim Entpacken kann kürzere Namen verlangen. Die
Studio-Ausgabe hat ein 64-MiB-Ressourcenbudget für BMP-Nutzdaten
und Archivverzeichnisse, auch wenn ZIP diese gut komprimieren würde.
Das Ergebnis enthält BMP-Dateien; die Vorlage ändert den Namen, nicht das
Dateiformat, wie bei [ScummC imgsplit](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/imgsplit.c#L41-L103).

[Im regulären Chrome-Studio abgenommen](https://github.com/nauen/adventure_studio/actions/runs/47239573266/artifacts/15791540281): Acht heruntergeladene BMP-Dateien entsprechen dem Original-ScummC in Dateiname, Palette und Pixelindizes. Die kleinere Randkachel hält beide sichtbaren Pixel, doppelte Namen werden abgewiesen. Unveränderte Originalbilder und unverändertes Leuchtturm-Projekt sind bestätigt.

[Erneuter Studio-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47253469145/artifacts/15801757942):
Das 100.001 Pixel breite Raster schneidet beide kleineren Vorlagen verlustfrei
auf ihre tatsächliche Größe zu. Die Dateibasis mit 96 Zeichen und die
zwölfstellige Nummer stehen im heruntergeladenen ZIP. Der Vergleich der
acht bisherigen Dateien mit ScummC und das unveränderte Projekt sind erneut
bestätigt.
