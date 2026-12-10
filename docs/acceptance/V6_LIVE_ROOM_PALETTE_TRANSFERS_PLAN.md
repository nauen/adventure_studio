# Laufende Raumfarben kopieren oder tauschen

Das normale Palettenwerkzeug setzt heute eine konkrete RGB-Farbe. Ein
Rätsel kann aber die Farbe, die zur Laufzeit bereits im Raum steht,
nicht als Quelle verwenden. Das soll über zwei Aktionen im vorhandenen
Palettenbereich möglich sein: „Raumfarbe kopieren“ und „Raumfarben tauschen“.

- Die beiden Palettenplätze sind ganze Zahlen von 0 bis 255. Die Quelle
  ist die **aktuelle**, nicht die ursprüngliche Raumpalette. Beim Kopieren
  bleibt die Quelle erhalten. Beim Tausch wechseln beide Plätze. Ein
  identischer Platz ist wie in der Runtime ein wirkungsloser Aufruf.
- Der gepinnte [ScummC-Quellstand](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L1025-L1029)
  stellt beide v6-Kernelaufrufe bereit. Unverändertes [ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3064-L3075)
  erwartet bei `copyColor` im Skript die Quelle vor dem Ziel, da es die
  Argumente beim Aufruf von `copyPalColor(dst, src)` umkehrt.
  [Die Implementierung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/palette.cpp#L1339-L1384)
  schreibt genau die adressierten Palettenplätze.
- Den vorhandenen Palettenbereich, die Modellvalidierung und die
  Farbvorschau wiederverwenden. Bei Escape muss ein Tausch nur einmal
  stattfinden: ein bereits ausgeführter Tausch darf im Aussprung nicht
  nochmals angewendet werden. Vor dem Tausch überspringen soll dagegen
  zum normalen Endzustand führen.
- Gezielter Nachweis im Leuchtturm: Erst eine Quellfarbe während des
  Spiels ändern, dann auf eine zweite Fläche kopieren und zwei
  unterscheidbare Farben tauschen. Die Nachbarfarbe bleibt unangetastet.
  Desktop/Mobil speichern, erneut öffnen und das gleiche Spiel nativ
  prüfen. Escape vor und nach dem Tausch sowie die Enden mitprüfen.

## Nachweis im regulären Studio

[Browser- und ScummVM-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/48440222767/artifacts/16351377442): Kopieren und Tauschen im
Interaktionseditor gespeichert, bei 430 px wieder geöffnet und bytegleich
exportiert. Unverändertes ScummVM bestätigt die geänderte Quelle, die
Kopie und beide vertauschten Farben bei unveränderter Nachbarfarbe. Escape
vor dem Tausch erreicht dasselbe Ergebnis; nach dem Tausch bleibt es
erhalten. Nach Rücksetzen bestehen beide bisherigen Leuchtturm-Endläufe.
