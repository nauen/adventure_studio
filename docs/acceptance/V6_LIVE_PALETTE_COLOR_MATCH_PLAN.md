# Den passenden Platz in der gerade sichtbaren Palette finden

Normale Interaktion: RGB-Farbe mit dem vorhandenen Farbwähler wählen
und das Ergebnis in einem Spielwert oder Listenplatz speichern.
Ein Rätsel kann so mit zwei wechselnden Raumfarben arbeiten, ohne
deren Palettennummer im Voraus festzuschreiben. Nicht dasselbe
wie die sichtbare Farbe eines bestimmten Bildpunkts.

[ScummCs `getColor`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L869-L870)
erreicht im klassischen
[Stock-ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp)
den aktuellen Palettenabgleich. Der
[Originalalgorithmus](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/palette.cpp)
quantisiert die Kanäle gemeinsam, sucht in der aktuell wirksamen
Palette und gibt einen passenden Index zurück. Nicht „lernende Farbe“
und nicht Vorkalkulation aus der ursprünglichen Studio-Palette.
Keine falsche 1:1-Garantie für beliebige RGB-Farben im v6-Profil.

## Gezielt im Spiel beweisen

Eine auffällige, vorher nicht in derselben quantisierten Farbklasse
vorhandene Farbe in Station 7 absichtlich zwischen Platz 5 und 9
versetzen. Dieselbe normale Abfrage auf dem Statusfeld erst unter
der ersten, dann unter der zweiten Palette auslösen. Zwei
unabhängige sichtbare Meldungen erwarten den jeweils realen Wert.
Rückkehr zur ersten Palette muss wieder den ersten Wert liefern.
Alle drei Abfragen benutzen denselben RGB-Eingabewert.

Normal am Desktop authorieren, bei 430 px wieder öffnen, denselben
Export im unveränderten ScummVM spielen. Beide bisherigen Enden und
Kontrollspielstand bestehen weiterhin. Noch kein laufender
Studio-/Spielnachweis in dieser Vorbereitung.
