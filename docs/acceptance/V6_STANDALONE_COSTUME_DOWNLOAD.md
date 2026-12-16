# Ein bestehendes SCUMM-Kostüm mit seiner Farbpalette herunterladen

Im normalen Figureneditor das gewünschte Kostüm wählen und **Kostüm und
Farbpalette herunterladen** anklicken. Das ZIP enthält eine klassische
ScummC-`COST`-Datei und die dazu passende indizierte BMP-Farbpalette.
Optional legt der Compiler eine Datei mit den Animationsnamen bei; ein
Präfix verhindert Namenskonflikte. Beim Export werden weder Projekt
noch Quelldaten verändert.

**Teilabnahme:** In Station 7 das Kostüm der Pilotin am Handy (390 px)
und Desktop (1440 px) heruntergeladen. Beide ZIPs sind bytegleich.
Die Vorschau aus dem originalen COST zeigt die gespeicherte Pose
pixelgenau. Der native Header enthält `PILOT_walk 8` und
`PILOT_gesture 24`; das anschließend gespeicherte Projekt ist
bytegleich zur Eingabe. [Browsernachweis](https://github.com/nauen/adventure_studio/actions/runs/47699807682/artifacts/16008137780).

Dieses Paket dient zum Weiterverwenden einer Kostümressource. Es ist
kein Import beliebiger COST-/SCOST-Dateien und kein Spiel- oder
Release-Paket. Die vollständige ScummC-v6-Abnahme bleibt offen.
