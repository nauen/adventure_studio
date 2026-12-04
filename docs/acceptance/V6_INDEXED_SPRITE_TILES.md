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
Das Ergebnis enthält BMP-Dateien; die Vorlage ändert den Namen, nicht das
Dateiformat, wie bei [ScummC imgsplit](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/imgsplit.c#L41-L103).

Abnahmekriterium: Die ZIP-Inhalte aus dem gewöhnlichen Chrome-Studio
müssen bei zwei vollständigen Rastern mit Original-ScummC in Dateinamen,
Palette und Pixelindizes übereinstimmen. Eine Randkachel wird ausdrücklich
als kleinere Datei geprüft, nicht mit dem C-Werkzeug gegen ein unpassendes
Raster verglichen. Doppelte Namen werden abgelehnt; das gespeicherte
Leuchtturm-Projekt und beide Originalbilder bleiben gleich.
