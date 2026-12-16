# Rätsel reagieren auf die Inventaranzahl

Im regulären Interaktionseditor **Anzahl im Inventar** als Bedingung
auswählen, Vergleich und Zahl setzen und wie gewohnt speichern. Die Bedingung
zählt die aktuell von der Spielfigur gehaltenen Inventarobjekte; sie ist weder
Stapelgröße noch Inventarplatz. Der Export vergleicht direkt das Ergebnis von
`getInventoryCount(VAR_EGO)`; eine zusätzliche Spielvariable ist nicht nötig.

## Abnahme – 04.12.2026

Im [regulären Studio](https://github.com/nauen/adventure_studio/actions/runs/47422011848/job/145352695803)
wurden zwei Ziehen-Varianten am Werkstattausgang des Leuchtturms angelegt:
höchstens drei Gegenstände sowie mindestens vier. Vergleich und Wert blieben
nach Speichern und frischem Öffnen erhalten. Das
[Browser-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/47422011848/artifacts/15889013326)
enthält das wieder geöffnete Projekt und seinen verlinkten Export.

Das [unveränderte ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47426714603/job/145369030365)
spielte exakt diesen Export ohne Neuübersetzung, mit 2 → 4 → 3 gehaltenen
Objekten. Dieselbe Aktion wechselte sichtbar violett → gold → violett.
Beide ursprünglichen Endläufe und Speichern/Laden bestanden. Das
[Laufzeitartefakt](https://github.com/nauen/adventure_studio/actions/runs/47426714603/artifacts/15891265938)
enthält identische verlinkte Dateien, Berichte und Screenshots.

Die gezielten Modelltests prüfen die Serialisierung, den direkten
ScummC-Ausdruck, die Ablehnung von Überschneidungen und ungültige Zahlen.
Die bisherige automatische Seitennavigation bleibt getrennt. Das Zählen des
Inventars anderer Figuren ist mit diesem Paket nicht abgenommen.

## Den Gegenstand an einer bestimmten Inventarposition prüfen

Im normalen Bedingungseditor „Inventarplatz“ wählen, einen benannten
Gegenstand oder „leer“ auswählen und die Position ab 1 angeben. „Ist“ und
„ist nicht“ können verschiedene Rätselreaktionen auslösen. Maßgeblich ist
die Reihenfolge im Inventar der gewählten Figur, nicht das sichtbare
Raster oder die gerade ausgewählte Inventarseite.

[Leuchtturm: Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49695549799/artifacts/16951794166):
In der Werkstatt reagiert dieselbe Aktion zuerst violett, dann nach dem
Einsammeln von Draht auf Platz 3 gold und nach dem Verbrauch wieder violett.
Beide ursprünglichen Enden bleiben erreichbar. Desktop und Handy speichern
bytegleich (Projekt-SHA-256
`6c0579900ae52f1005a4b35cc98cae9b0ef5f8d734e489498f2bcd91f76c9bd1`)
und exportieren bytegleich (ZIP-SHA-256
`e9f74fd6df3f01e93d0dd8382254ce7decf6c96c807d27f60c8190941ec6a270`).
Andere Träger und der leere Platz sind in gezielten Modell- und
Compiler-Tests geprüft, nicht in diesem Lauf.
