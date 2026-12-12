# Ein Objekt in einem anderen Raum direkt schalten

**Stand: Abnahme vorbereitet.** Die Statuskonsole im Technikgang soll
das Werkzeug im Kontrollraum ausblenden und wieder einblenden, ohne dabei
die Spielfigur zu versetzen. Dazu im vorhandenen Schritt „Objektzustand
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
