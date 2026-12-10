# Native Raumblöcke aus einem fertigen Paket entnehmen

**Im normalen Studio-Inspektor nachgewiesen; keine neue Laufzeit- oder Phasenabnahme.** Wer ein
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

## Nachweis im regulären Studio

- [Gepinnter sld, fünf Raumblöcke](https://github.com/nauen/adventure_studio/actions/runs/48600502544/artifacts/16430483665):
  Beide Ausgaben stammen aus genau denselben Raumobjekten. Alle fünf
  Blöcke sind bytegleich mit den nativen Ausschnitten des Standard-ZIPs.
- [Chrome Desktop und 430 px](https://github.com/nauen/adventure_studio/actions/runs/48601045199/artifacts/16431980786):
  Service und ResRoom sind ohne Änderung oder Rekompilierung als ganze
  Blöcke geladen. Wechsel des Raums löscht den alten Download; bei
  „Alle Räume“ bleibt der einzelne Raumblock deaktiviert. Auswahl und
  Dateinamen folgen den tatsächlichen IDs.
- Das verwendete Standard-ZIP (SHA-256
  `09e14c2f638a19c70f33ad7a17761bcb59fbf3de7253804ab65e3f9c7462432a`)
  ist bytegleich mit dem [bereits in unverändertem ScummVM gespielten
  Station-7-Export](https://github.com/nauen/adventure_studio/actions/runs/48584764734/artifacts/16423038772).
  Ein einzelner LFLF-Block bleibt eine Diagnose-/Ressourcendatei.
