# Eine Raumpalette im laufenden Spiel überblenden

Im Szenenablauf soll ein vorhandener Palettensatz sichtbar eingeblendet
werden, etwa Abendlicht statt eines harten Farbsprungs. Dafür sind weder
ein Raumwechsel noch ein neues Hintergrundbild nötig. Die Grafik behält
ihre Farbindizes; die ausgewählten Farbplätze erreichen nach und nach
ihre Zielfarben.

- [ScummC `roomPalManipulate`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L403-L405)
  gibt Palettensatz, ersten Platz, exklusive Grenze und Dauer an. Der
  [unveränderte v6-Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1980-L1986)
  nutzt die Zielpalette des laufenden Raums. Der
  [native Farbübergang](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/palette.cpp#L870-L924)
  startet mit der tatsächlich aktuellen Farbe und zählt Spielbilder,
  nicht Millisekunden. Das unterscheidet den Ablauf von einem harten
  Palettenwechsel, einem Wechsel der Hintergrundgrafik oder einem
  Kameraeffekt.
- Der normale Studio-Export erzeugt bereits benannte
  [Raumpalettensätze](V6_ROOM_PALETTE_SETS.md). Für den neuen Ablauf
  diese Pakete und die Farbauswahl wiederverwenden. Im ersten nativen
  Versuch nur einen Farbplatz überblenden; eine angrenzende Farbe im
  gewählten Zielsatz unterscheiden, damit ein falscher Grenzbereich
  sichtbar wird. Die UI kann den Bereich inklusiv benennen, obwohl
  die Engine das Ende exklusiv interpretiert.

Die kurze Prüfszene zeigt Start-, Zwischen- und Zielfarbe im selben
Raum. Danach gehört „Raumpalette überblenden“ in die normalen
Szenenaktionen: Zielpalette und Dauer wählen, speichern, erneut öffnen
und denselben Export im unveränderten ScummVM prüfen. Für Escape muss
derselbe gewählte Bereich korrekt am Ziel landen, ohne unabhängige
Farbplätze zu überschreiben. Abgeschnittene oder gleichzeitig
überlagerte Übergänge nicht vor der ersten üblichen Szene vertiefen.

Dieser Prüfzweig verändert die laufende Abnahme der Spielaktionen
nicht. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48380064804/artifacts/16324140633) bestätigt die Zwischenfarbe im selben Raum und den unveränderten angrenzenden Farbplatz. Der Studio-Ablauf ist noch nicht angebunden.

Die v6-Engine speichert die exklusive Obergrenze als Byte und die Dauer als vorzeichenlosen 16-Bit-Zähler. Der maximal überblendbare Bereich endet daher bei Farbplatz 254.

## Nachweis im regulären Studio

[Browser- und Laufzeitbeleg](https://github.com/nauen/adventure_studio/actions/runs/48384125997/artifacts/16325222746): Eine benannte Zielpalette und anschließend die Grundpalette wurden im normalen Interaktionseditor eingestellt und bei 430 px erneut geöffnet. Beide Exporte sind bytegleich. Unverändertes ScummVM bestätigt Zwischenfarbe, unveränderten Nachbarplatz, Rückkehr zur Grundfarbe nach Ablauf und Escape sowie beide Leuchtturm-Enden.
