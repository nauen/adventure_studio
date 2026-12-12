# Spielablauf vor oder nach Speichern und Laden starten

**Umgesetzt und geprüft (Teilnachweis für 2-V6).** Für einen spielweiten Hintergrundablauf kann
man unter „Starten“ zwischen „Vor Speichern oder Laden“ und „Nach
Speichern oder Laden“ wählen. Beispielsweise lässt ein Spiel einen
Status noch in den Spielstand einfließen und berechnet danach seine
Anzeige neu. Dafür ist kein eigenes Speichermenü nötig.

Der gepinnte [ScummC-Header][variables] bezeichnet die entsprechenden
v6-Skriptvariablen als `VAR_GUI_ENTRY_SCRIPT` und
`VAR_GUI_EXIT_SCRIPT`. Der [klassische ScummVM-Ablauf][engine] startet
die Skripte vor und nach dem Speicher- oder Ladeversuch. Das sind
keine getrennten Benachrichtigungen für Erfolg, Fehler, manuelles
Speichern und Zwischenstand. Der normale Ablaufstart bildet keine
Garantie, dass ein wartendes Skript vor dem Sichern fertig wird.
Ein Ladeversuch kann den vorherigen Spielzustand und seine laufenden
Abläufe ersetzen. Projekte ohne diese Auswahl behalten ihren bisherigen
Exportpfad.

## Nachweis im regulären Studio

[GitHub Actions mit Originalartefakt][artifact] belegt beide Auslöser
im normalen Station-7-Editor und das Wiederöffnen bei 430 px.
Beide Exporte sind bytegleich
(`7b51ed34722141821e7ed1474b05855a4dc14e71d82564fdb8b948494d509563`).

Im unveränderten ScummVM zeigt das Statuspult 0, nach dem spielgesteuerten
Speichern 11, nach der nächsten Spieländerung 111, nach dem Laden des
Zwischenstands wieder 11 und nach manuellem Speichern 22. Der beim
Speichern früh erhöhte Wert steht im Zwischenstand; der späte Auslöser
läuft nach dem Laden erneut. Manuelles Speichern ließ den Zwischenstand
unverändert. Beide bisherigen Spielenden und der Kontrollspielstand
blieben erhalten. Fehlerfälle, manuelles Laden und Start aus dem
ScummVM-Launcher sind keine separaten Nachweise.

[artifact]: https://github.com/nauen/adventure_studio/actions/runs/49002864032/artifacts/16629965042
[variables]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/include/scummVars6.s#L87-L92
[engine]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/scumm.cpp#L3071-L3112
