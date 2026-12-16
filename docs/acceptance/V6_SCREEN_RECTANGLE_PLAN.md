# Spielgrafik: eine Fläche im laufenden Bild füllen

In einer Interaktion soll eine Autorin ein rechteckiges Signal oder eine
Abdeckung direkt im laufenden Spiel zeichnen können. Sie wählt zwei gegenüberliegende
Bildecken und eine Farbe der Spielpalette im üblichen Interaktionseditor.
Keine neue PNG-Ressource und kein zusätzlicher Hotspot: Der Originalhintergrund
und seine Klickbereiche bleiben unverändert.

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L614-L616)
  kompiliert fünf Werte zu 0xA6. [Stock v6](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2623-L2631)
  nimmt zwei Eckpunkte und die Farbe in dieser Reihenfolge.
- [Zeichnen in ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/gfx.cpp#L1436-L1525)
  wählt anhand der ersten Y-Koordinate den Bildschirmbereich, sortiert die
  Ecken innerhalb dieses Bereichs, zählt die Endpixel mit und schneidet an
  der Bildschirmgrenze ab. Ein Punkt ist eine gültige Ein-Pixel-Fläche.
  Das sind Bildkoordinaten, keine Hotspot-Weltkoordinaten.
- Die Fläche ist ein Zeichenbefehl, kein dauerhaftes Raumobjekt. Die
  Wiederherstellung aus dem Hintergrund per Farbwert -1 funktioniert
  [nur im Hauptbild](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/gfx.cpp#L1527-L1554);
  nicht als unbeschränkten Paletteintrag anbieten. Falls als „Bildbereich
  wiederherstellen“ gebündelt, Use im Hauptbild prüfen und Engine-Fehler
  bei Aktionen außerhalb dieses Bereichs ausschließen.
- Kleine Abnahme: Im Leuchtturm den Farbindex aus der aktuellen Szene
  auswählen, im normalen Editor zwei Ecken setzen, bei 430 px wieder öffnen
  und exportieren. Im gleichen stock ScummVM das Signal nach Auslösen mit
  korrekt gefüllten Ecken und unverändertem Rand messen; der Auslöser
  bleibt anklickbar. Ein Szenenwechsel zeichnet das Original wieder.
  Beide bisherigen Endläufe bleiben Regression.

Die Fläche ist eine momentane optische Aktion, kein Spielzustand. Beim
Überspringen noch nicht gezeigte Rechtecke werden nicht nachträglich
gezeichnet. Auslösen, Schreiben und Lesen von Zuständen bleiben getrennt.

[Browser- und Laufzeitnachweis](https://github.com/nauen/adventure_studio/actions/runs/48284193839/artifacts/16274480968): Auswahl im Studio
gespeichert und bei 430 px wieder geöffnet. Unverändertes ScummVM
zeichnet im selben Export exakt 1.972 Bildpunkte einschließlich der
Ecken. Die angrenzenden Pixel und beide bisherigen Endläufe bleiben intakt.
