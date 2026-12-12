# Laufende Abläufe prüfen den tatsächlichen Spielzustand

**Vorbereitung.** Eine Wartungsprüfung in Station 7 entscheidet nach
einem Wartepunkt: Ist das Werkzeug im Kontrollraum sichtbar? Trägt der
Wartungsroboter etwas? Die Autorin wählt im vorhandenen Wenn-/Sonst-Editor
den benannten Objektzustand oder die Inventaranzahl einer Figur. Eine
vorab angelegte und synchron gehaltene Hilfsvariable ist nicht nötig.

Die native Funktion liest den Zustand an der Stelle der Entscheidung,
nicht beim Start. Ausstehende Entscheidungen sehen bei Escape den
dann aktuellen Zustand; eine bereits ausgeführte Entscheidung wird
nicht wiederholt. Raumübergreifende Objekte werden eindeutig aufgelöst.
Dasselbe Auswahlprinzip gilt in einem benannten Hintergrundablauf,
einschließlich „nur fortsetzen, wenn“ und Mehrfach-Fallauswahl.

**Abnahme:** In der normalen Studio-Oberfläche beide Quellen, mindestens
einen wirklichen Dann-/Sonst-Fall und einen von der Figur unabhängigen
Hintergrundtest anlegen. Desktop speichern, am Handy öffnen und
bytegleich exportieren. Im unveränderten ScummVM zwischen Start und
Entscheidung den tatsächlichen Objektzustand oder das Inventar ändern;
Ergebnis, gemeinsame Fortsetzung und Escape vor bzw. nach der
Entscheidung beobachten. Beide normalen Station-7-Enden und den
vorhandenen Kontrollspielstand bewahren.
