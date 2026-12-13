# Ein Objekt in einem anderen Raum direkt schalten

Die Statuskonsole im Technikgang kann das Werkzeug im Kontrollraum
ausblenden und wieder einblenden, ohne dabei die Spielfigur zu versetzen. Dazu im vorhandenen Schritt „Objektzustand
setzen“ das Werkzeug am Namen mit Raumzusatz wählen. Gleichnamige lokale
Objekte bleiben getrennt. Unbekannte Ziele und nicht vorhandene dritte
Bildzustände werden weiterhin abgewiesen.

Der native Zustand gehört zur globalen Objekttabelle. ScummVM markiert nur
ein bereits vorhandenes Objekt im aktuellen Raum zum Neuzeichnen; nach
Betreten des Zielraums zeigt es den geänderten Zustand. Nicht über
Raumwechsel, Spielevariablen oder Rohskripte nachbilden. Bei Escape muss
eine ausstehende Änderung in der gewählten Reihenfolge stattfinden, eine
bereits ausgeführte nicht wiederholt werden.

**Abnahme:** Beide Richtungen im Desktop-Editor anlegen, am Handy öffnen,
die gespeicherte Auswahl erneut laden und bytegleich exportieren.
Unverändertes ScummVM: Ausblenden, Einblenden und Escape vor dem Wechsel.
Die Figur bleibt bis zum gewöhnlichen Ausgang im Technikgang. Nach jedem
Verlassen den tatsächlichen Werkzeug-Pixelbereich im Kontrollraum prüfen.
Beide Station-7-Enden und den bestehenden Kontrollspielstand im selben
Export mit unverändertem Spielpfad prüfen.

## Nachweis im regulären Studio

[Desktop und Handy](https://github.com/nauen/adventure_studio/actions/runs/48974094044/artifacts/16616692818): Beide Richtungen im normalen Editor
gespeichert, die gespeicherte Auswahl bei 430 px wieder geöffnet und
ohne Änderung erneut gespeichert. Die Exportarchive sind bytegleich
(SHA-256 `2f3a2f0786eebfff6c671f0d7779ed44546b7eb9221ba917adb88726ba9bf587`).

[Unverändertes ScummVM mit genau diesem Export](https://github.com/nauen/adventure_studio/actions/runs/48976556624/artifacts/16618013046): Die Figur
blieb bis zum normalen Raumwechsel im Technikgang. Im Kontrollraum wurde
das Werkzeug zuerst sichtbar (240 passende Bildpixel), nach der Aktion
unsichtbar (0), nach dem Wiedereinblenden erneut sichtbar (240) und
nach Escape während des Warteschritts unsichtbar (0). Beide bestehenden
Spielenden und der Kontrollspielstand blieben erhalten. Ein gezielter
Quelltest sichert außerdem die Reihenfolge Lesen → Ändern → Lesen auch
bei Escape. Andere Aufrufkontexte sind nicht Teil dieses Nachweises.
