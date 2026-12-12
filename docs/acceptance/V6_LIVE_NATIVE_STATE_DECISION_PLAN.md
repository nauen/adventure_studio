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

## Nachweis im regulären Studio

[GitHub Actions](https://github.com/nauen/adventure_studio/actions/runs/48988483200/job/150677355126)
prüft 23 gezielte Modell-/Exportfälle und den normalen Editor. Im
[Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/48988483200/artifacts/16623081559)
sind gespeichertes Desktop- und Handyprojekt und beide Exporte bytegleich.
Die im unveränderten ScummVM gespielte ZIP hat SHA-256
`a03ac1e4b7e4c37d85c21a139d8d4fa10c1e3f06cb0eac13809b39e345ed0c2c`.

Die Entscheidung nach der Wartezeit erkennt das sichtbare bzw. nicht
sichtbare Werkzeug in einem anderen Raum. Escape vor der Entscheidung
liest den aktuellen Zustand, Escape danach wiederholt sie nicht. Der
Hintergrundablauf setzt bei leerem Roboterinventar fort und endet, wenn
der Roboter das Relais trägt. Beide Station-7-Enden und der bestehende
Kontrollspielstand bleiben erhalten. Nicht Teil dieses Spielnachweises
sind alle Mehrfach-Fälle oder tiefe Verschachtelung.
