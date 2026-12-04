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

## Danach den Bewegungszustand getrennt prüfen

ScummC führt außerdem `isActorMoving` (0x8A). Der
[unveränderte Classic-v6-Handler in ScummVM 2.8](https://raw.githubusercontent.com/scummvm/scummvm/v2.8.0/engines/scumm/script_v6.cpp#L1503-L1506)
gibt die interne Bewegungsmaske zurück, nicht eine gemessene Pixelbewegung.
Der [Actor-Quelltyp](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/actor.h#L1167-L1175)
unterscheidet unter anderem Bewegung, Drehen und eingefrorenen Zustand.
Ein einfaches „nicht null“ sollte daher nicht ohne gesonderten Nachweis
als „Figur läuft“ beschriftet werden.

Der nächste Nachweis verwendet die bereits gemessenen Station-Positionen:
derselbe Actor vor dem Auftrag, während der tatsächlichen Bewegung,
nach Ankunft und beim Drehen am Platz. Erst danach die benötigte
Autorenbedingung benennen. Figurenanwesenheit und Figurenbewegung bleiben
zwei getrennte Nachweise, auch wenn derselbe Bedingungseditor sie anbietet.
