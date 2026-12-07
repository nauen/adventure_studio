# Professor: den Wert des gewählten Archivfachs merken

## Autorenaufgabe

Nach Auswahl eines Archivfachs kann dasselbe Foto den momentanen Fachwert
in einem anderen Spielwert merken. Eine andere Interaktion prüft den
gemerkten Wert auch dann, wenn inzwischen ein anderes Fach ausgewählt ist.
Das ermöglicht Schlösser und Rätsel, deren Lösung sich im Spiel ändert,
ohne für jeden Wert eine eigene Interaktionsvariante anzulegen.

Im normalen Interaktionseditor „Wert übernehmen“ wählen, „Wert übernehmen
aus“ und „Zielwert“ einstellen. Keine freie Syntax, kein Expertenmodus.
Vorhandene Spielvariablen und feste oder gewählte Listenplätze sind
mögliche Quellen und Ziele. Bei einer ungültigen Quell- oder Zielposition
bleibt das Ziel unverändert. Escape führt ausstehende Aktionen einmal und
in der richtigen Reihenfolge aus. Die Zuweisung ist keine Referenz, spätere
Änderungen an der Quelle überschreiben den gemerkten Wert nicht.

## Abnahme vor Integration

- Im vorhandenen Professor-Projekt am Foto einen ausgewählten Fachwert
  übernehmen und beide Felder nach normalem Speichern und mobilem
  Wiederöffnen prüfen. Browser-ZIP unverändert an Stock ScummVM übergeben.
- Fächer 2 und 4 tragen zwei unterschiedliche Werte. Jeweils die Auswahl
  ändern, denselben Schritt auslösen und an einem zweiten Objekt den
  richtigen gemerkten Wert prüfen. Änderung der Auswahl allein darf den
  gemerkten Wert nicht ändern. Danach mit Auswahl 0 denselben Schritt
  auslösen: letzter gültiger Wert bleibt. Beide alten Enden bleiben
  spielbar; Spielfortschritt und gemerkter Wert bleiben nach Laden.
- Keine vollständige Abnahme weiterer Operatoren, Ausdrucks- oder
  Vergleichsvarianten. Relevante frühe Escape-Variante gezielt prüfen,
  wenn bewegte Sequenzen im Abnahmepfad verwendet werden.

## Bestanden im normalen Studio und in ScummVM

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47795025374/artifacts/16049265409) speichert den Schritt, öffnet ihn in einem frischen
Handy-Viewport und zeigt Quelle und Ziel wieder an. Projektdatei und
Spiel-ZIP sind bytegleich mit dem [ursprünglichen Browser-Export](https://github.com/nauen/adventure_studio/actions/runs/47794445489/artifacts/16048851756).
ZIP-SHA-256: `cca7929476f5f28a73c4acd5b3e2129273d189566f59ff4d6ee6834aff2899fa`.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47794445489/artifacts/16047629302) spielt genau diesen Export. Übernehmen
aus Fach 2 merkt 11. Die Auswahl von Fach 4 allein lässt 11 stehen; erst
erneutes Übernehmen merkt 23. Ein Versuch mit Auswahl 0 lässt 23
stehen. Nach Neustart und Laden ist 23 weiterhin sichtbar. Beide
bisherigen Enden blieben erreichbar. Escape und zwei dynamische
Listenpositionen sind im Modell bzw. Export geprüft, aber nicht Teil
dieses Laufzeitnachweises.
