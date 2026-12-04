# Rätsel reagieren auf das tatsächliche Inventar

Im regulären Interaktionseditor unter der ersten Bedingung
**Im Inventar: Gegenstand** auswählen. **1** trifft nur zu, wenn die
Spielfigur ihn gerade besitzt; **0** trifft zu, wenn sie ihn nicht besitzt.
Zwei Varianten derselben Interaktion können die beiden Fälle unterschiedlich
behandeln. Gegenstände aus anderen Räumen erscheinen ebenfalls in der Auswahl.
Eine zusätzliche Spielvariable ist nicht nötig.

Der Export liest den Besitzer des Inventarobjekts direkt mit
`getObjectOwner` und vergleicht ihn mit der Spielfigur. Das ist keine
Abfrage des Aussehens oder der Sichtbarkeit des Objekts im Raum. Der Studio-Pfad
fragt Besitz der Spielfigur ab, nicht den frei wählbaren Besitzer oder Transfer
zwischen Figuren.

## Abnahme – 04.12.2026

Zwei Ziehen-Varianten am Werkstattausgang des Leuchtturms reagieren
unterschiedlich auf den Draht. Der [Chrome-Test](https://github.com/nauen/adventure_studio/actions/runs/47401329472/job/145280219489)
hat die Varianten im regulären Studio angelegt, gespeichert, aus der
gespeicherten Datei wieder geöffnet und exportiert. Das
[Browser-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/47401329472/artifacts/15877626207)
enthält das Studio-Projekt und den verlinkten Export aus dem wieder
geöffneten Projekt.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47406421989/job/145298070047)
hat ohne Neuübersetzung genau diesen Export geladen. Die sichtbare Reaktion
wechselt vor Aufnahme → im Inventar → nach Verbrauch von violett → gold →
violett. Die bisherigen Endläufe und Speichern/Laden bestehen weiterhin.
Das [Laufzeitartefakt](https://github.com/nauen/adventure_studio/actions/runs/47406421989/artifacts/15880695558)
enthält die beiden nativen Berichte, Bildschirmbilder und die verglichenen
Dateien. Die SHA-256-Werte beider verlinkter Spieldateien stimmen bytegenau
mit dem Browser-Bericht überein.

Der Kurztest prüft außerdem eine raumübergreifende Auswahl, veraltete
Ressourcenreferenzen und die Ablehnung mehrdeutiger Varianten. Belegt ist
dieser Besitzpfad, nicht die gesamte native Objektbesitz-Funktion.
