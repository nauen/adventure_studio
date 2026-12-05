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
