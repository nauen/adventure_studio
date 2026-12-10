# Der native Inventarplatz wächst mit dem Adventure

**Standardexport im normalen Studio und unveränderten ScummVM nachgewiesen.**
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
- Der normale Export zählt die tatsächlichen aufnehmbaren Raumobjekte
  aus allen Räumen. Text, Dekoration und erneutes Erwähnen
  desselben Objekts belegen keinen neuen Platz. Ein übergebener
  Gegenstand bleibt dasselbe Inventarobjekt, unabhängig vom Besitzer.
  Kein zusätzlicher Regler im Editor. Unveränderte kleine Projekte
  behalten denselben Linker-Aufruf. Keine pessimistische Aufsummierung
  von Deko und keine Angabe „unbegrenzt“.
- Der Standardexport bindet diese Berechnung ein. Eine eigene
  [Story-Prüfung](V6_STORY_OPTIONAL_PICKUP_REACHABILITY_PLAN.md) vermeidet
  Kombinationen unbeteiligter Gegenstände, ohne aus dem echten Spiel
  Gegenstände oder Rätselzustände zu entfernen.
- `-max-array` behandelt separate Speicherplätze für Wertelisten; nicht
  als Inventaroption vermischen.

## Nachweise

- [Gepinnter Linker und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48603284190/artifacts/16433545262):
  Dieselbe Kompilierung hält bei einer Tabelle mit 24 Plätzen
  21 Testgegenstände gleichzeitig. Bei 20 Plätzen meldet ScummVM
  den alten Inventarfehler. Nur MAXS im Index ändert sich.
- [Normaler Desktop-/Handy-Autorenablauf](https://github.com/nauen/adventure_studio/actions/runs/48606638937/artifacts/16433383348):
  Den 21. Aufnahmeschritt über die normale Interaktion hinzufügen,
  speichern, bei 430 px neu öffnen und exportieren. Beide ZIPs sind
  bytegleich, der verlinkte Index meldet 24 Plätze.
- [Unverändertes ScummVM: speichern und neu starten](https://github.com/nauen/adventure_studio/actions/runs/48608838500/artifacts/16435660968):
  Die 21 Gegenstände belegen die Seiten 8, 8 und 5 vor und nach
  dem Laden desselben Spielstands. Datei und Desktop-/Handy-Export
  bleiben unverändert.
- [Vollständiger Station-7-Gegencheck](https://github.com/nauen/adventure_studio/actions/runs/48608118601/artifacts/16435937711):
  Dasselbe ZIP belegt den nativen Vergleich bei 21 gehaltenen Objekten.
  Beide bisherigen Endläufe und der unveränderte Kontrollspielstand
  wurden getrennt aus dem gleichen Paket bestätigt.
