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

## Abnahme

In einer Kopie des Leuchtturms im regulären Studio zwei Ziehen-Varianten am
Werkstattausgang anlegen. Den Draht als Bedingung und unterschiedliche sichtbare
Reaktionen wählen. Speichern, frisch öffnen und exakt dieses Projekt exportieren.
In unverändertem ScummVM vor der Aufnahme, mit Draht im Inventar und nach
Verbrauch im vorhandenen Rezept klicken. Die Reaktion muss von *fehlt* auf
*vorhanden* und wieder auf *fehlt* wechseln. Die bisherigen Endläufe samt
Speichern/Laden bleiben unverändert.

Der Kurztest prüft außerdem eine raumübergreifende Auswahl, veraltete
Ressourcenreferenzen und die Ablehnung mehrdeutiger Varianten. Der
Chrome-/Laufzeitnachweis steht bis zur Auswertung aus.
