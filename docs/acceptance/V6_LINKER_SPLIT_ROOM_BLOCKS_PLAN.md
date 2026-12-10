# Native Raumblöcke aus einem fertigen Paket entnehmen

**Konfliktfreie Vorbereitung; keine Studio-Abnahme.** Wer ein
fertiges Spiel analysiert, kann bereits einzelne Ressourcen
herunterladen. Der fehlende ScummC-Linker-Arbeitsweg ist der komplette
native Raumblock einschließlich Skripten, Geräuschen, Kostümen und
Schriften, ohne die einzelnen Ressourcen wieder zusammensetzen zu müssen.

- Im normalen Export-Inspektor neben der Raumauswahl „Raumblock
  herunterladen“ anbieten. Dieselbe Datei für direkt gebaute oder
  hochgeladene Standardexporte. Die ID stammt aus LOFF, ein vorhandener
  Raumname dient zur Auswahl, nicht als Pfad. Der Name lautet wie
  bei sld `tentacle-004.lflf`.
- Der tatsächliche [Befehl ist `-rooms`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L1379-L1397),
  auch wenn das alte Manpage-Beispiel `room` druckt.
  [Die Ausgaben sind Diagnoseblöcke](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L1478-L1525)
  ohne den normalen Spielindex und nicht als spielbares Paket zu
  kennzeichnen. `-rooms` ist nicht die Option für Raumnamen.
- [Beide Linkerwege schreiben denselben LFLF-Container](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L1036-L1118).
  Im bestehenden, schon validierten Format mit Schlüssel 0x69 den
  Originalblock unverändert zurückgeben. Keine Konvertierung, keine
  künstliche Größen- oder Raumgrenze. Andere Ressourcenpfade, ZIP
  und normales Spiel bleiben unverändert.

Kleinste Abnahme: Das reale sld verarbeitet dieselben Raumobjekte in
beiden Modi. Alle fünf Station-7-Downloads müssen den originalen
Diagnoseblöcken exakt entsprechen. Im normalen Browser Service
am Desktop und bei 430 px anwählen, den vollständigen nativen
Block laden und gegen den Linkernachweis prüfen. Das unangetastete
Standardpaket bleibt spielbar; einzelne Diagnoseblöcke sind keine
neue spielbare Distributionsform.
