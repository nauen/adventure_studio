# Native Bedingung für Actor-Aufenthalt (Vorbereitung)

Bei einer Interaktion in Airlock soll eine Variante prüfen können, ob der
vorhandene Actor SpeakerRobot im aktuellen Raum steht. Classic v6 stellt
`getActorRoom(Actor)` bereit. Mit `VAR_ROOM` wird die aktuelle Szene
verglichen, nicht die Autorenzuordnung eines Actors aus der Projektdatei.

## Isolierter Prüflauf

Im vorhandenen Station-Projekt drei freie Verben verwenden: WindowPanel /
Open stellt den Robot von seinem vorhandenen Platz in Service nach Airlock,
WindowPanel / Close stellt ihn exakt zurück; HatchPanel / Open zeigt in
beiden Fällen den passenden Fensterzustand. Die erwartete Folge lautet
abwesend, anwesend, abwesend; dazu sind der Robot im Bild, der unabhängige
Fensterindikator und die beiden bisherigen Endläufe zu prüfen.

Die drei Quelländerungen müssen sich ohne Rest entfernen lassen. Die alten
Window-, Hatch-, Evacuation- und Launch-Push-Wege bleiben unverändert.
Die vorbereitete Fixture prüft den kanonischen Station-Stand und die
v6-Abfrage 0x8C. Kein bereits geprüfter Studio-Autorenpfad. Nach dem
Sound-Paket denselben typisierten Editor für Actor-Aufenthalt erweitern,
nicht parallel seine Produktdateien ändern.
