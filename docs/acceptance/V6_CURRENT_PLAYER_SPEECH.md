# Die jeweilige Spielfigur sprechen oder denken lassen

**Regulärer Autorenweg:** In einer gesprochenen Zeile oder einem Gedanken
„Spielfigur“ statt eines festen Figurennamens wählen. Die Auswahl ist
sichtbar und bleibt beim Neuöffnen erhalten. Das Spiel verwendet die
Figur, die in diesem Augenblick gesteuert wird. Die Daten und der Export
bereits gespeicherter Interaktionen ändern sich dadurch nicht.

Im [Browser-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/48812430097/artifacts/16536138672) wurde absichtlich zuerst eine
benannte Figur und danach „Spielfigur“ gewählt. Zwei Gedanken und eine
fest zentrierte, unvertont gesprochene Zeile wurden gespeichert, in
einer frischen 430-px-Sitzung wieder geöffnet und bytegleich exportiert:
`a2e83541ea4f7979cf1862378afdcb4a6d59a60db219d714fd2245d0844f40bb`.

Der [native Nachweis](https://github.com/nauen/adventure_studio/actions/runs/48817401579/artifacts/16538129740) spielt genau dieses Browser-Artefakt
in unverändertem ScummVM: Gedanke über der Technikerin in Service,
Gedanke nach Wechsel zur Pilotin in der Schleuse, dort die fest
zentrierte Zeile, dann wieder der Gedanke der Technikerin. Die Position
der Figur und der tatsächlich gezeichnete Text wurden separat gemessen.
Beide Enden und der Kontrollspielstand bleiben erhalten.

**Compiler-Zuordnung:** Der Export wählt den aktuellen Sprecher mit
[`egoPrintBegin`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L772-L785) und verwendet dann die
[gemeinsamen Textschritte](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L60-L120). Das ist kein zusätzlicher
Editor pro Befehlsname. Belegt sind der über der Figur platzierte
Gedanke und die fest zentrierte unvertonte Zeile. Rand, Schriftfarbe,
dauerhafte Vorgaben und eingesprochene VOC-Aufnahmen nach Wechsel sind
keine Ergebnisse dieses Nachweises.
