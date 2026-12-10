# Der native Inventarplatz wächst mit dem Adventure

**Konfliktfreie Vorbereitung. Noch kein neuer Produkt- oder Spielnachweis.**
Ein Adventure kann mehr als 20 aufnehmbare Objekte definieren.
Die Inventarseiten sind bereits unabhängig von der Anzahl sichtbarer
Plätze pro Seite. Eine größere Sammlung darf nicht nur deshalb
abbrechen, weil der Standard-Linker ursprünglich auf 20 steht.

- Der [gepinnte Linker](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L1380-L1394)
  nutzt 20 als Standard für `-max-inventory`. Im
  [v6-MAXS](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/resource.cpp#L1294-L1305)
  liest ScummVM ein 16-Bit-Feld; [es nutzt die ganze reservierte
  Inventartabelle einschließlich Slot 0](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L60-L74).
  „Inventory full, 20 max items“ ist also ein Exportstandard, kein
  SCUMM-v6-Limit von zwanzig Autorenobjekten.
- Der normale Export soll die tatsächlichen aufnehmbaren Raumobjekte
  aus allen Räumen zählen. Text, Dekoration und erneutes Erwähnen
  desselben Objekts belegen keinen neuen Platz. Ein übergebener
  Gegenstand bleibt dasselbe Inventarobjekt, unabhängig vom Besitzer.
  Kein zusätzlicher Regler im Editor. Unveränderte kleine Projekte
  behalten denselben Linker-Aufruf. Keine pessimistische Aufsummierung
  von Deko und keine Angabe „unbegrenzt“.
- Der vorbereitete reine Kapazitätshelfer ändert noch nicht den
  laufenden Export. Den Unterschied mit **derselben** ScummC-Übersetzung
  bestätigen: feste Inventartabelle 20 meldet den nativen Fehler,
  die aus der Story abgeleitete Tabelle hält 21 neue Gegenstände
  gleichzeitig. Eine normale Raumbedingung reagiert auf die
  Inventaranzahl, nicht nur auf das neue MAXS-Feld.
- Danach den Helfer in den Standardexport binden. Im normalen Studio
  ein Projekt mit größerer Sammlung speichern, bei 430 px wieder
  öffnen und das bytegleiche Desktop-/Handy-Paket in unverändertem
  ScummVM spielen. Beim normalen Laden bleiben die Gegenstände
  vorhanden. Vorhandenes kleines Exportprofil und Seitennavigation
  als Regression. `-max-array` behandelt separate Speicherplätze
  für Wertelisten; nicht als Inventaroption vermischen.
