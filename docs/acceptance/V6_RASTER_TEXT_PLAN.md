# Station 7: Text direkt ins Bild zeichnen

**Autorenablauf abgenommen.** Im normalen Interaktionseditor
„Bildtext zeichnen“ wählen, einen Text eingeben und bei Bedarf beide
Bildschirmkoordinaten setzen. Die Aktion zeichnet direkt und wartet
nicht auf einen Figuren-Dialog. Eine gewöhnliche Raummeldung bleibt
ein eigener Schritt.

- [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47675880159/artifacts/15998039680) legt den Bildtext an, bearbeitet ihn, speichert,
  öffnet ihn in einer frischen Sitzung wieder und exportiert das Spiel.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47676295313/artifacts/15998359288) zeigt den Bildtext bei (120, 54)
  (2380 sichtbare Pixel) und die unabhängige Raummeldung
  bei (120, 28) (3240 Pixel). Während der Raummeldung sind
  im Bildtextbereich noch 2380 Pixel
  Unterschied zum Ausgangsbild messbar. Die NPC-Ausschnitte sind
  pixelgleich; beide bisherigen Enden und der Kontrollspielstand bleiben.
- Export-SHA-256: `7cd178cb32735c9828506b34c45a5eff06a1708fb04b68c5be3f5223e5539504`. Speicherdatei, ZIP und
  beide native Dateien sind über exakte Hashes verknüpft.

[ScummVM nutzt dafür 270 Byte einschließlich Abschlusszeichen](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/string.cpp#L1206-L1227).
Das ist nicht der 512-Byte-Puffer der Raummeldung. Bildtext ändert
nicht die gespeicherte Raumgrafik. Weitere Redraw- und Escape-Fälle,
Farbe und weitere Ausgabekanäle bleiben offen.

## Ausrichtung und rechter Rand eines Bildtexts

Im selben Formular stehen „Standard“, „Linksbündig“ und „Zentriert“ am
gewählten X-Punkt zur Wahl. Ein optionaler rechter Rand begrenzt nur diese
Aktion. Ein leeres Feld setzt keinen Rand; die Koordinate 0 bleibt ein
eigener Wert.

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48091981678/artifacts/16183281086)
prüfen denselben Export. Die normale Bearbeitung änderte den Text,
setzte die Zentrierung sowie den rechten Rand X=172 und öffnete die
Datei bei 430 px wieder. Im nativen 2x-Bild lag der veränderte
Bildtextbereich bei X=370 bis zur exklusiven Grenze X=538.
Die anschließende Raummeldung war sichtbar, die NPC-Bilder blieben
pixelgleich. Beide bisherigen Endläufe und der Kontrollspielstand
blieben erhalten. Export-SHA-256: `48969bb8c9e3c89675c6f157aedac074853ae8ad2fe09e524a9de68114f26135`.

Das setzt keinen neuen Standard für spätere Aktionen. Nicht belegt sind
dauerhaft gespeicherte Layoutoptionen und weitere Escape- oder Redraw-Fälle.
