# Rätselwerte in einer Tabelle bearbeiten

Eine Autorin legt im vorhandenen Bereich für Spielwerte eine kleine
Wertetabelle an. Sie wählt Zeile und Spalte als Quelle oder Ziel einer
Aktion bzw. Bedingung, etwa für ein Schaltbrett oder eine Raummatrix. Eine
neue Spalte verschiebt die Bedeutung alter Zellverweise nicht. Ein
bestehendes Projekt mit einfachen Wertelisten bleibt unverändert.

- Im regulären Editor eine Tabelle mit zwei Zeilen und drei Spalten
  anlegen, eine Zelle ändern und eine andere dagegen prüfen; nach
  Wiederöffnung dieselben Zellbezüge bestätigen.
- Im exportierten Spiel zwei ungleiche Werte an (1, 3) und (2, 1)
  auseinanderhalten. Eine Änderung und ein Speichern/Laden dürfen nur
  die gewählte Zelle betreffen. Querformat deckt vertauschte Achsen auf.
- Für das Testprojekt bestehen beide bisherigen Spielenden weiter.
  Prüfen, dass der Browser-Export die echte native zweidimensionale
  Allokation verwendet und nicht eine emulierte Tabelle im Studio.

[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L824-L840)
kompiliert `dimInt2` mit Zeilen- und Spaltenobergrenze;
[Tabellenzellen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1416-L1427)
werden als `Liste[zeile,spalte]` adressiert. Die Eingabe beginnt bei 1.
In [klassischem ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L283-L304)
sind Bit-, Nibble- und Byte-Arrays im Interpreter keine davon
verschiedenen Speicherformate. Text-Arrays sind dagegen anders und
werden getrennt geprüft. Geometrie, dynamisch gewählte Zellen und das
Freigeben eines Arrays nicht allein aufgrund der Allokation als belegt
zählen.

## Nachweis im regulären Studio

Im Professor-Projekt legt der normale Editor eine Tabelle mit zwei
Zeilen und drei Spalten an. Eine Aktion am Foto schreibt 513 in
Zeile 1, Spalte 3. Eine vorhandene Antwort prüft diese Zelle und
zusätzlich die unveränderte Zelle in Zeile 2, Spalte 1. Vor dem
Schreiben erscheint die Antwort nicht; nach dem Schreiben und
erneuten nativen Laden erscheint sie.

Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48467364431/artifacts/16364263185) enthält das gespeicherte Projekt, die bytegleichen
Desktop-/Handy-Exporte und die Wiedergabe in unverändertem ScummVM.
Die beiden bisherigen Enden funktionieren unverändert. Dynamische
Zelladressen und Texttabellen sind nicht Teil dieses Nachweises.
Die [separate Prüfung dynamischer Zelladressen](V6_DYNAMIC_GRID_CELLS_PLAN.md#nachweis-im-regulären-studio)
belegt laufzeitabhängige Achsen in Worttabellen.
