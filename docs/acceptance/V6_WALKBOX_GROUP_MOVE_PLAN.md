# Zusammenhängende Laufbereiche verschieben

Im normalen Raumeditor einen verbundenen Korridor mit seiner
Rätselsperre verschieben, ohne die Boxen einzeln neu zu zeichnen.
[ScummC-Boxedit](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/boxedit.c#L1555-L1609)
erlaubt die gemeinsame Auswahl und Bewegung von Boxen; der beobachtete
Nutzen ist eine geometrisch zusammenhängende Änderung mit einmaligem Undo,
nicht die Nachbildung seiner GTK-Tastaturkürzel.

Im vorhandenen Laufbereichswerkzeug die betroffenen Boxnamen markieren,
einen horizontalen und vertikalen Versatz im Raum wählen und die Gruppe
in der vorhandenen Vorschau sehen. Erst „Verschieben“ übernimmt alle
Punkte in einem Schritt. Das übliche Undo gilt für die ganze Auswahl.
Außerhalb des Raums oder bei einer abreißenden bestehenden expliziten
Kante werden keine Teiländerungen gespeichert; der Hinweis nennt das
betroffene Boxpaar. Eine abreißende Kante kann vom Autor ausdrücklich
entfernt werden. Nicht geometrisch erzeugte importierte Routen und
bereits bestehende Boxnummern unverändert weiterführen. Räume ohne
explizite Matrix behalten den üblichen nativen Auto-Routing-Pfad.

**Abnahme im vorhandenen Leuchtturm:** im Werkstattraum zwei verbundene
Boxen verschieben. Lage, gemeinsame Kante und andere Räume prüfen, einmal
rückgängig machen, erneut ausführen und regulär am Desktop und bei
430 Pixeln öffnen und exportieren. Beide ZIPs müssen gleich sein.
Unverändertes ScummVM prüft den verlegten Bereich, den vorherigen
verlassenen Seitenbereich, die weiterhin spielbare Sicherungsaufgabe samt
Rückweg sowie beide Leuchtturm-Enden. Eine an die Box gebundene
Rätselsperre wird zusätzlich im Modelltest erhalten. Die Modellprobe ersetzt keines
dieser Browser- oder Spielfenster.

## Nachweis im regulären Studio

[Chrome 1440/430](https://github.com/nauen/adventure_studio/actions/runs/48949137366/artifacts/16605779856):
In der Leuchtturm-Werkstatt wurden beide Boxen um (+12, +10) verschoben.
Vorschau, Rückgängig/Wiederholen, Speichern und mobiles Wiederöffnen
sind geprüft. Der normale Desktop-/Handy-Export ist bytegleich
(SHA-256 `6fbf3510d802ce40cc146e9c97380918d2b30cc6e1f13e40acc243e0509c7c80`);
die gemeinsame Kante und die Routenmatrix bleiben erhalten.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48951356887/artifacts/16606937833)
spielte exakt diesen Export. Das gemessene Figurenbild steht links bei
X≈19, erreicht die verschobene Seitenbox, wird vom früheren oberen
Rand an die neue Kante geführt und erreicht wieder die Hauptbox.
Die Sicherungsaufgabe und der Spielabschluss funktionieren im
ununterbrochenen Lauf sowie nach nativem Laden des Kontrollspielstands.
Die unveränderte Zuordnung einer Rätselsperre ist separat im Modelltest
belegt; der Spieltest prüft keine verschobene aktive Boxsperre.
