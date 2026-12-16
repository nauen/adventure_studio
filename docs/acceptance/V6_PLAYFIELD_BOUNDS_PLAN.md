# Vertikalen Spielbereich für eine Szene festlegen

Im normalen Interaktionseditor kann eine Szene die Grenzen des Spielbildes
im nativen 320×200-Bild vorübergehend ändern. Die obere und untere Kante
gehören zur gewählten Szenenvariante; beide Felder leer verwenden das
Standardbild. Das skaliert keine Grafik und setzt keine Farbe für die
entstehenden Bänder. Die normale Aufteilung und aktive Spielleiste kehren
nach der Szene und nach Escape zurück. Spieleingaben werden während der
abweichenden Ansicht gesperrt, der Zeiger bleibt separat steuerbar.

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

## Technischer Vorbeleg

[Separater Test im unveränderten ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48321950380/artifacts/16292844868): ein zuvor erzeugtes Testmotiv verschiebt sich exakt um 16 Pixelzeilen; es kehrt pixelgleich in die Standardansicht zurück. Das belegt die Engine, noch keinen Studio-Export.

Der Autoren-Test speichert die Grenzen regulär und öffnet sie bei 430 px wieder. Der exportierte Leuchtturm muss die Verschiebung und beide Rückwege zeigen. Eine zuvor ausgeblendete Spielaktion bleibt auch nach Escape ausgeblendet und lässt sich erst getrennt zurückholen. Die übrigen Aktionen, das Tastenkürzel und beide bisherigen Enden müssen weiter funktionieren.

## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48340524585/artifacts/16303697815): Auf dem Desktop
angelegt und bei 430 px erneut geöffnet. Der Browserexport ergibt in
ScummVM exakt 16 Pixelzeilen Verschiebung. Nach dem normalen Ende und
nach Escape sind Spielbild und sichtbare Aktionen wieder dieselben. Die
vorher verborgene Aktion bleibt verborgen und kehrt erst beim getrennten
Zurückholen des Menüsatzes zurück. Escape stellte das Bild in
0.12 Sekunden statt nach der vollen
6-Sekunden-Szene wieder her. Ein bestehendes Tastenkürzel und beide
Leuchtturm-Endläufe wurden geprüft.
