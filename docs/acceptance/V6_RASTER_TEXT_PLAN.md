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
Farbe, Ausrichtung und Ausgabekanäle bleiben offen.
