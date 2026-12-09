# Leuchtturm: Einen Raum an der richtigen Tür betreten

**Vorbereitung.** Der Designer wählt im normalen Interaktionswerkzeug
einen Zielraum mit einem vorhandenen Eintrittsobjekt. Mehrere Türen in
denselben Raum landen an ihrem jeweiligen Anlaufpunkt. Dort stehen
bleiben oder ausdrücklich zu einem zweiten Punkt gehen ist getrennt
wählbar. Kein Fallback auf den Raummittelpunkt, wenn ein Eintrittsobjekt
falsch benannt, gelöscht oder nicht in diesem Zielraum liegt.

Der [ScummC-v6-Eintrag](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L976-L981)
hat vier Argumente. Der [v6-Handler](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1695-L1717)
setzt den Spieler am Zielobjekt, richtet die Kamera neu aus und läuft nur
bei ausdrücklich gesetztem X zu einem zweiten Punkt. Das ist nicht bloß
der bereits vorhandene Raumwechsel oder ein späteres Versetzen der Figur.
Nach Escape darf der Wechsel nur einmal und erst nach Wiederherstellung
von Eingabe und Cursor laufen. Bestehende Rückweg- und Rätselsperren
nicht durch neue generische Türregeln ersetzen.

## Nachweis

Im bestehenden Leuchtturm-Projekt zwei vorhandene passende
Eintrittspunkte über den normalen Editor belegen; optionalen Nachlauf
nur für einen Weg setzen. Frisch wieder öffnen und denselben Export im
unveränderten ScummVM spielen. Vor der ersten Bewegung Weltposition und
Blickrichtung nachweisen, beim zweiten Weg den Zwischenpunkt und die
eigentliche Ankunft getrennt messen. Gegenprobe: eine gesperrte Tür
bleibt zu, nach Escape wird genau ein gültiger Übergang ausgeführt,
und beide vorhandenen Endläufe bleiben erreichbar. Für ungültige
Zielobjekte bleibt das Modell fail-closed.
