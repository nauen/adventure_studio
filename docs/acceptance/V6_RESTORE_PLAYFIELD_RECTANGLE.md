# Raumhintergrund in einem Bildausschnitt wiederherstellen

In einem normalen Interaktionsablauf „Hintergrund im Bildausschnitt
wiederherstellen“ wählen und die beiden gegenüberliegenden Ecken
eintragen. Die Aktion kopiert den aktuellen Raumhintergrund in den
Ausschnitt. Sie kann eine dort vorübergehend gezeichnete Farbfläche
entfernen, stellt aber keinen früheren Frame wieder her. In den
Raumhintergrund eingeprägte Grafik bleibt Teil dieses Hintergrunds.
Das Spielmenü und der Textrand sind nicht Teil des aktiven Spielbilds.

Der [Leuchtturm-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/49412172033/artifacts/16819600639)
speichert Zeichnen und Wiederherstellen im regulären Projekt, öffnet
es bei 430 px wieder und exportiert an beiden Breiten bytegleich
(`8badcaa18beb54a5dc478defcaca6276c9e5213520dfb76be17013e8f63237ab`).
Unverändertes ScummVM färbt 1.972 Bildpunkte und stellt dieselben
1.972 Pixel mitsamt den Ecken exakt wieder her. Nachbarpixel und
beide vorhandenen Spielenden blieben unverändert. Andere
Grafikprofile oder Escape wurden dafür nicht separat abgenommen.
