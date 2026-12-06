# Station 7: Text direkt ins Bild zeichnen

**Vorbereitung für 2-V6, keine Abnahme.** Das Statusfeld zeichnet einen
Text an die gewählte Bildschirmposition, ohne eine Figur sprechen zu
lassen oder mit dieser Aktion auf einen Untertitel zu warten. Eine
zweite Aktion nutzt separat die abgenommene Raummeldung.

- **Autorenprobe:** „Bildtext zeichnen“ anlegen, den Text ändern,
  speichern, in frischer Sitzung wieder öffnen und regulär exportieren.
- **Stock-Prüfung:** Im selben Export erscheint „RASTER LABEL“ im
  Bildbereich bei (120, 54); danach wird in einem getrennten Bereich
  die gewöhnliche Raummeldung sichtbar. NPC-Ausschnitte, beide bisherigen
  Enden und Kontrollspielstand bleiben unverändert.
- [Vorversuch in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47674408080/artifacts/15997854783)
  zeichnet den Bildtext sichtbar mit 2.380 Pixeln und bestätigt beide
  Enden. Er verwendet ein gezieltes Quellstück, keinen UI-Export.
- [ScummVM nutzt für diesen Kanal einen 270-Byte-Textpuffer](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/string.cpp#L1206-L1227)
  inklusive Abschlusszeichen. Das ist nicht der 512-Byte-Puffer der
  Raummeldung. Bildtext ist keine Änderung der gespeicherten
  Raumgrafik; Bildschirmaufbau, Ausrichtung, Farbe und weitere
  Aufrufkontexte sind separat zu prüfen.
