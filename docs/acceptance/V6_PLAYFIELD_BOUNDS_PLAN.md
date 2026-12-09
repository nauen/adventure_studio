# Vertikalen Spielbereich für eine Szene festlegen

Ein normaler Interaktionsschritt kann die Grenzen des Spielbildes im
nativen 320×200-Bild ändern. Das ist keine neue Auflösung und skaliert
keine Grafik. Der Autor wählt die obere Kante und das Ende des Bildes,
z. B. für vorübergehende Balken über und unter einer Zwischenszene. Die
klassische Aufteilung lässt sich anschließend wiederherstellen.

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L373-L380)
  stellt setScreen mit zwei Operanden bereit. Das
  [Beispiel](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L991-L996)
  verwendet 0 und 144.
- [ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2102-L2106)
  übergibt die Werte an
  [initScreens](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/gfx.cpp#L335-L391).
  Für das klassische Ziel ohne Plattform-Offset sind das Textband 0 bis
  obere Kante, das Hauptbild bis zur unteren Grenze und die Spielleiste
  bis Zeile 200. Das zweite Argument ist keine Höhe. Physische Grenzen
  ohne erfundene Einzel-Voreinstellungen: 0 ≤ oben < unten ≤ 200.
- Die Anweisung legt Bildpuffer neu an. Vor der Studio-Freigabe in
  unverändertem ScummVM prüfen, welches Neuzeichnen für einen laufenden
  Raum nötig ist. Die normale Eingabe und Aktionsleiste nicht versehentlich
  unbenutzbar machen; mit einer reinen Szenenaktion beginnen, die nach
  einer sichtbaren Pause und bei Escape ausdrücklich zurückstellt.
- Kleiner Abnahmefall: bestehendes Leuchtturm-Motiv mit zwei verschieden
  markierten Höhen verwenden, die aktive Bildzone sichtbar verschieben
  und exakt zurückstellen. Desktop-Speichern, Wiederöffnung bei 430 px,
  einen Studio-Export in ScummVM abspielen. Pfeil/Tastenkürzel,
  Begrenzung, zurückgekehrte Aktionsleiste und beide bisherigen Endläufe
  separat prüfen. Keine Vermischung mit einer horizontalen Kamerafahrt
  oder mit Farbfüllung als Ersatz für den nativen Spielbereich.
