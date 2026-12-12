# Spielablauf vor oder nach Speichern und Laden starten

**Vorbereitung (2-V6).** Für einen spielweiten Hintergrundablauf kann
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

**Nachweis geplant:** Die zwei Auslöser im normalen Station-7-Editor
auswählen, bei 430 px wieder öffnen und bytegleich exportieren.
Sie ändern denselben Spielwert um 1 bzw. 10. Das Statuspult meldet
zuerst 0, nach Sichern 11, nach einer Spieländerung 111, nach Laden
wieder 11. Damit steht nur die frühe Änderung im Zwischenstand; die
späte Änderung läuft nach dem Laden erneut. Manuelles Speichern soll
22 ergeben, ohne den vorherigen Zwischenstand zu verändern. Die
bisherigen beiden Spielenden samt Kontrollspielstand bleiben Regression.

[variables]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/include/scummVars6.s#L87-L92
[engine]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/scumm.cpp#L3071-L3112
