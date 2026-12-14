# LH06: Zusammenhängender Raumworkflow am Leuchtturm

LH06 ist am bestehenden Leuchtturmprojekt abgenommen. [Durchgehender Nachweis in Chrome und unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47120175207/artifacts/15731214635): vier visuelle Bearbeitungen, Wiederöffnen, Browserexport, Prüfung der Originalrätsel und beide Endläufe.

## Autorenaufgabe

Die Werkstatt bekommt eine überarbeitete Raumgrafik. Der zum vorhandenen Sicherungsrätsel gehörende Hotspot wird an das sichtbare Motiv verschoben. Die begehbare Fläche wird an die neue Kulisse angepasst; der Eingang vom Hafen erhält eine gültige Ankunft. Das Projekt bleibt dasselbe: keine neue Demo, keine nachträgliche JSON- oder Exportkorrektur.

1. Das Leuchtturmprojekt öffnen und mit einem klar auffindbaren Einstieg die Werkstatt bearbeiten. Hintergrund, Hotspots und begehbare Flächen arbeiten mit derselben Raumauswahl und Vorschau; ein Werkzeugwechsel ändert nicht eigenmächtig den Raum.
2. Hintergrund ersetzen, den bestehenden Hotspot für die Stromwiederherstellung visuell verschieben und die begehbare Fläche per Bildklick anpassen. Ein Klick außerhalb des Bildes oder eine ungültige Grundfläche darf nichts stillschweigend speichern. Nicht gespeicherte Eckpunkte und gespeicherter Projektzustand müssen unterscheidbar bleiben.
3. Den Eingang Hafen → Werkstatt prüfen und seine Ankunft auf eine freie Stelle der geänderten Fläche setzen. Bei einer Vorschau des anderen Raums sind Quellraum, Ausgang und Zielraum eindeutig sichtbar; die Vorschau darf nicht unbemerkt das Bearbeitungsziel wechseln.
4. Über den normalen Studio-Download speichern, die heruntergeladene Datei erneut öffnen und erst dann exportieren. Neue Grafik, Position, Geometrie und Ankunft müssen nach der Wiederöffnung vor dem Export sichtbar und unverändert sein.

## Prüfnachweis

- Den bestehenden Browser- und nativen Leuchtturmtest behalten. Für LH06 einen kurzen, fokussierten Browserpfad ergänzen, der alle vier Änderungen an derselben Werkstatt vornimmt. Bestehende Helfer für Bildkoordinaten verwenden. Keine DOM- oder Fixture-Injektion der Projektdaten nach dem Öffnen.
- Die erwarteten Bildabmessungen und den neuen Bildinhalt, die Hotspot-ID und Position, die gespeicherten Eckpunkte sowie den Eintritt nach Download und Wiederöffnung vergleichen. Andere Hotspots und die vorhandene Rückverbindung dürfen sich nicht ändern. Im Browser dieselbe Raumauswahl beim Werkzeugwechsel und nach einem ungültigen Versuch prüfen.
- In unverändertem ScummVM exakt den Browserexport verwenden. Ankunft an der neuen Stelle, Bewegung auf dem neuen Weg und keine Bewegung in einen eindeutig ausgeschlossenen Abschnitt belegen. Den verschobenen Hotspot im bestehenden Sicherungsrätsel verwenden, dann den unveränderten Rückweg und das vorhandene Ende belegen. Einen optischen Marker in der neuen Kulisse nutzen, damit ein alter Export nicht irrtümlich besteht.
- Die aktuelle Lighthouse-Regression deckt bereits einzeln visuell bearbeitete Ankunft und Walkbox sowie weitere native Autorenfunktionen ab. Diese Checks ersetzen nicht den durchgehenden LH06-Arbeitsablauf.

Technischer Einstieg: `tests/gradio_browser_lighthouse.py` (Bildklick, Eingang `Harbor / Door` nach `Workshop`, Walkbox 1), die vorhandenen Gradio-Bedienungen für Raumhintergrund, Hotspot, Ankunft und Walkbox und ihre bereits verwendeten Projektdienste. Keine neue Projektstruktur oder zweites Bearbeitungsmodell einführen. Die Produktänderung an der gemeinsamen Gradio-Datei folgt erst nach Integration von PF06.

## Verifizierter Startpunkt

`tests/test_lighthouse_room_workspace.py` reproduziert den Verlust des versetzten Sicherungskastens: (48,100) nach dem Bearbeiten, aber wieder (24,100) nach dem Öffnen und bei der Export-Komposition. Die Hintergrundmarkierung und der Walkbox-Zuschnitt bleiben erhalten. Im aktuellen verknüpften Editor erlaubt der Story-Positionierungsdialog nur reguläre Story-Inventargegenstände; der Sicherungskasten ist ein generiertes Szenenobjekt. Die Lösung muss also seine Position als ausdrücklich bearbeitet erhalten, ohne Story-Objektidentität, Rätsel, Inventarregeln oder alte Projektdateien umzudeuten. Reguläre Story-Gegenstände behalten ihren bisherigen Bearbeitungspfad.

Die native Route misst Werkstatt-Ankunft und linke Walkbox-Grenze bereits aus der Laufzeit. Den Sicherungskasten-Bereich für LH06 aus dem tatsächlich exportierten Raumobjekt und der festen Werkstatt-Bildgeometrie ableiten; der bestehende Prüfbereich liegt fest auf der alten Position. Den neuen Kulissenmarker zusätzlich und getrennt prüfen, damit ein alter Export nicht durch einen aus seinen eigenen Daten abgeleiteten Klick bestehen kann. Unveränderte Referenzläufe behalten ihre bisherigen Erwartungen.

## Regression: Hafenstart bleibt beim Bearbeiten erhalten

Ein erneutes Laden desselben Raumformulars darf einen noch nicht übernommenen Kamerastart nicht zurücksetzen. Der [gezielte Chrome- und ScummVM-Lauf vom 14.12.2026](https://github.com/nauen/adventure_studio/actions/runs/49200695531) setzt den Hafenstart visuell auf (68,100), übernimmt ihn mit der Kamerafolge und prüft dieselben Werte im Download, nach weiteren Raumänderungen, nach Wiederöffnung und im Export. Aus genau dem Browserexport wurden beide Leuchtturm-Endläufe und das Laden des Spielstands in unverändertem ScummVM erneut bestätigt. [Prüfartefakt](https://github.com/nauen/adventure_studio/actions/runs/49200695531/artifacts/16713156655). Die bestehende Abnahme wird dadurch nicht erneut gezählt.
