# In einer Figur eigene Zustände speichern

Ein Ablauf kann einem bestimmten NPC einen eigenen Wert geben und ihn
später wieder lesen, ohne den Wert anderer Figuren zu ändern. Im
vorhandenen Interaktionseditor wird die Figur gewählt; eine gemeinsame
Auswahl benennt die nativen Speicherplätze ab 1. Beim Lesen kann der
Autor das Ergebnis direkt in seinen Spielwert schreiben. Keine
Experten- oder Opcode-Liste.

[ScummC setzt und liest die Figurenwerte](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L487-L491),
der [Lesebefehl](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L916-L920)
adressiert Figur und Platz. Die
[klare v6-Speichergrenze](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.h#L190-L202)
sind 27 vorzeichenbehaftete Wortwerte; die
[Runtime](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L3768-L3777)
indiziert mit 0 bis 26. Der Editor setzt Platz 1 auf den ersten
nativen Platz um. Kein zweiter globaler Zwischenspeicher als Ersatz.

**Kleine Abnahme:** In Station 7 schreibt ein sichtbarer Ablauf −513
in Platz 1 der Technikerin und 42 in Platz 2. Der gleichnamige Platz
des Roboters bleibt 0. Die Werte werden später gelesen und steuern eine
sichtbare Antwort. Desktop-Editor speichern und bei 430 px wieder
öffnen; denselben Export bytegleich im unveränderten ScummVM prüfen.
Nach Laden bleiben die Werte unterscheidbar; beide bisherigen Enden
bleiben spielbar. Ein Wechsel der Animationsgrafik ist kein notwendiger
Teil dieser Grundfunktion.
