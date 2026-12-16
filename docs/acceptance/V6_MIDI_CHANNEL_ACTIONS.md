# MIDI-Kanäle im laufenden Musikstück steuern

Im Interaktionseditor einen MIDI-Kanal des gewünschten Stücks auswählen.
Die Aktionen stellen den Kanal leiser oder lauter, schalten ihn stumm oder
wieder ein. Sie starten das Stück nicht; es muss bereits laufen. Andere
Kanäle spielen weiter. Die Auswahl zeigt Kanäle mit gespielten Noten, nicht
die Spurnummern des MIDI-Datei-Editors. VOC-Effekte und Stimmen sind davon
unabhängig.

[Browser-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/49511205872/artifacts/16864288554):
In Station 7 Kanal 1 eines Stücks mit zwei Kanälen auf 39 % setzen,
stummschalten, auf 100 % setzen und wieder einschalten. Das gespeicherte
Projekt bei 430 Pixeln wieder geöffnet und bytegleich exportiert.

[Spiel-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/49511294709/artifacts/16866981229):
Unverändertes ScummVM spielt denselben Export. Die Messung unterscheidet
den leiseren, stummen und wieder hörbaren Kanal 1; Kanal 2 bleibt durchgehend
hörbar. Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.
Andere Geräteprofile und der Erhalt der MIDI-Einstellungen nach Laden eines
Spielstands sind separat zu prüfen.
