# Raumobjekte direkt in einem Wenn-/Sonst-Zweig ändern

**Vorbereitung.** Eine Druckprüfung in Station 7 stellt am Ende je nach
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
