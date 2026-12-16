# Eine versetzte Figur im Zielraum sprechen lassen

In einer gewöhnlichen Rauminteraktion **Gesprochene Zeile** auswählen.
Das Sprecherfeld bietet neben Figuren des aktuellen Raums auch Figuren an,
für die das Projekt einen gültigen Transfer in diesen Raum vorsieht. Eine
nicht erreichbare Figur bleibt ausgeschlossen. Die vorhandene Zeile
behält ihr Datenformat; raumgebundene VOC-Auswahl und der native
Sprechbefehl ändern sich nicht.

## Nachweis im regulären Studio

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/48766513790/artifacts/16513822553)
speicherte im Kontrollraum von Station 7 die Zeile „Der Roboter ist jetzt
hier.“ und öffnete sie bei 430 Pixeln wieder. Beide normalen Exporte sind
bytegleich: SHA-256
`7de4031c58b5fe9445265c534f9382397b8ccf246749f88a39f48a842afd0b37`.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48776199411/artifacts/16519417594)
spielte exakt diesen Export. Dieselbe Interaktion zeigte vor dem Transfer
keinen Untertitel; nach dem Transfer erschien der gespeicherte Satz
und verschwand wieder. Beide Spielenden und der Kontrollspielstand
blieben erhalten. Geprüft wurde der Untertitel einer benannten Figur;
keine neue Kostümdarstellung, Mundanimation oder Aufnahme im Zielraum
ist damit nachgewiesen.
