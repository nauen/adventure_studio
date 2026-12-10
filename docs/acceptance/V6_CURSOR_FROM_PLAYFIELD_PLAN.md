# Einen Bildausschnitt im Spiel als Mauszeiger übernehmen

Für ein Rätsel kann der Spieler einen sichtbaren Gegenstand kurz als
Mauszeiger übernehmen, etwa in einem Montage- oder Auswahlmodus. Das
Studio kann heute ein vorab importiertes Cursorbild verwenden, aber
nicht den aktuellen sichtbaren Bildausschnitt übernehmen.

- Der [gepinnte Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L981-L987)
  nutzt für `grabCursor(x,y,w,h)` im klassischen v6 die Kerneloperation
  4. [ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/cursor.cpp#L292-L302)
  kopiert Pixel aus der für Y zuständigen Bildfläche. Das ist der
  tatsächlich gezeichnete Ausschnitt, kein Export eines vorbereiteten
  Inventarbildes und kein Mitschnitt des Betriebssystem-Bildschirms.
- Rechteck, Klickpunkt und optionalen transparenten Farbplatz im
  gewöhnlichen Eingabe-/Zeigerbereich zeigen. Zum Projektzeiger
  zurückkehren können; vorhandene Zeiger-/Eingabesichtbarkeit und
  Raumwechsel bleiben erhalten. Für Escape zuerst die Reihenfolge der
  sichtbaren Fläche klären, damit kein Ausschnitt in einem anderen
  Raum aufgenommen wird.
- Nur tatsächlich vorhandene Bildflächen und zulässige Cursorgröße
  zulassen. Der [native Puffer](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/scumm.h#L1318)
  hat 16.384 Bytes; [Kopie und Farbdarstellung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/cursor.cpp#L426-L450)
  hängen zusätzlich von Bytes pro Pixel und aktivem Dithering ab.
  Rechteck vollständig in dieselbe aktive Bildfläche legen und bei
  veränderter Spielfeldhöhe im Spiel gegenprüfen; keine harte Größe
  aus dem vorhandenen Importformular übernehmen.
- Kleiner Beleg in Station 7: Ein zuvor geänderter sichtbarer Marker
  wird zum Zeiger, statt dass seine ursprüngliche Quelldatei erscheint.
  Der gewählte Klickpunkt löst die erwartete Aktion aus. Nach
  Wiederherstellung ist der normale Projektzeiger zurück. Bei nicht
  mitgeschnittenen Hardware-Zeigern den Cursor mit dem bestehenden
  nativen Zeigernachweis prüfen, nicht aus einem leeren Screenshot auf
  das Ergebnis schließen. Speichern, bei 430 px wieder öffnen und
  denselben Export im unveränderten ScummVM testen.

## Vorarbeit: Nativer Bildausschnitt

Das Rechteck zählt seine Randpixel mit. Es braucht keine Auffüllung auf
Acht-Pixel-Blöcke wie ein importiertes Zeigerbild. Entscheidend ist die
tatsächliche Aufteilung von `setScreen`: Ein Ausschnitt bleibt vollständig
im Spielfeld. Der Grenztest deckt die reguläre und eine verschobene
Aufteilung sowie den Klickpunkt ab.

Im DOTT-v6-Profil erlaubt VGA maximal 16.384 Pixel. ScummVM kann für dieses
Profil auch EGA-Dithering wählen; dabei vervierfacht sich der Platzbedarf.
Nur große Ausschnitte (> 4.096 Pixel) brauchen daher eine Modusprüfung.
Der klassische ScummVM-Modus 13 lässt in diesem Fall den vorhandenen
Zeiger unverändert. Kleine Ausschnitte bleiben in beiden Modi möglich.
Diese Regel ist ein Quell- und Modellbefund, noch kein Spielnachweis.

## Nachweis im regulären Studio

Ausschnitt und Wiederherstellung im normalen Interaktionseditor
angelegt, gespeichert und bei 430 px wieder geöffnet. Unverändertes
ScummVM übernimmt zwei tatsächlich im laufenden Spiel gezeichnete Farben
pixelgenau. Der Vergleich der aufgenommenen Pixel an der Zeigerposition
belegt den versetzten Klickpunkt. Anschließend kehrt der normale
Projektzeiger zurück. Beide Station-7-Enden und der Kontrollspielstand
bleiben erhalten.

[Browser-Export vom aktuellen Stand](https://github.com/nauen/adventure_studio/actions/runs/48454089594/artifacts/16358850107) und
[gespieltes ScummVM-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/48453939602/artifacts/16357533685) enthalten dasselbe gespeicherte
Projekt und bytegleiche Desktop-/Handy-Exporte (SHA-256
`d6fdd9354530d23363876895d978a7aab25b92c9708d6c1ca7c3a3a2928a7aef`). Geprüft wurde die gewöhnliche
VGA-Spielfläche; EGA und andere Bildschirmbereiche sind nicht Teil dieses
Spieltests.
