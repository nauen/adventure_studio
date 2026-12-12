# Raumobjekte direkt in einem Wenn-/Sonst-Zweig ändern

Eine Druckprüfung in Station 7 stellt am Ende je nach
aktuellem Druck eine sichtbare Statuslampe an oder aus. Autorinnen sollen
das Raumobjekt im vorhandenen Dann-/Sonst-Zweig auswählen, ohne erst
Hilfswerte oder einen getrennten Hintergrundablauf anzulegen.

Derselbe native Zustand und dieselben sichtbaren Objektabhängigkeiten
wie beim gewöhnlichen Zustandsschritt gelten auch im Zweig. Ein bereits
angewandter Zweig wird nach Escape nicht neu entschieden. Seine
Objektänderungen müssen mit den gewöhnlichen Objektschritten in der
geschriebenen Reihenfolge stehen; ein alter Zustand vor dem Zweig darf
das Ergebnis nach Escape nicht wieder überschreiben. Warteaktionen und
zeitverbrauchende Inszenierung in den Zweigen sind damit nicht abgedeckt.

**Abnahme:** Beide Zweige normal im Editor einstellen, speichern, am
Handy neu öffnen und bytegleich exportieren. Im selben nativen Export
den Druck früh, spät und gar nicht wechseln. Ohne Escape und bei Escape
vor bzw. nach dem Vergleich Zustand der Lampe und gemeinsamen
Folgeschritt prüfen. Beide normalen Station-7-Enden und den
bestehenden Kontrollspielstand bewahren.

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48970689534/artifacts/16615254223) prüften denselben
in Station 7 erstellten Ablauf. Desktop (1440 px) und Handy (430 px)
öffneten den gespeicherten Zustand erneut; die Export-ZIPs sind bytegleich
(SHA-256 `5d15bc6163afffa7520df03a12deb9cd558021eb96d7633deb8e189498577735`).
ScummVM sah die Lampe im normalen Sonst-Zweig und bei Escape nach derselben
Entscheidung (je 168 passende Bildpixel), nicht im Dann-Zweig oder bei Escape
vor der Entscheidung nach bereits geändertem Druck (je 0). Ein nativer
Objektzustandsvergleich bestätigte den gewählten Zustand und der gemeinsame
Folgeschritt lief in allen vier Fällen. Beide regulären Enden und der
Kontrollspielstand blieben erhalten. Der gezielte Modell-/Exporttest prüft
auch, dass eine vorangestellte Zustandsänderung das Ergebnis nicht überlagert.

Die beiden nach dem Test vorgenommenen Produktänderungen vermeiden eine
wiederholte Exportprüfung pro Schritt und klären den Ablehnungstext. Die
betroffenen generierten Raumquellen sind vor und nach dieser Vereinfachung
bytegleich; neun gezielte Modell- und Exporttests blieben grün.
