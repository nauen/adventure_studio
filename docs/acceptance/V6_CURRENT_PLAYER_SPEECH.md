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

## Linksbündiger Text mit rechter Kante nach dem Figurenwechsel

Der [separate Station-7-Lauf](https://github.com/nauen/adventure_studio/actions/runs/49411804458/artifacts/16819920514)
bearbeitet die bestehende unvertonte Zeile im normalen Formular:
„Spielfigur“, „Fest, linksbündig“, (112, 52), rechte Grenze 198.
Die Werte blieben beim Wiederöffnen bei 430 px erhalten; beide
Exporte sind bytegleich
(`96e7c1cef1f12fae664158be993516c5d5f0a9f69f7c763712c62a23cbf1faae`).
Unverändertes ScummVM zeigt nach dem Figurenwechsel links
ausgerichteten Umbruch an der gesetzten Kante. Der gemeinsame
Textkanal nutzt B8 47 und B8 43 nach der Sprecherauswahl mit B9 FE.
Beide Enden, der Kontrollspielstand und der anschließende Gedanke
nach Rückkehr zur vorherigen Spielfigur bleiben gleich. Es wurde
kein neuer Editor und keine getrennte Alias-Schreibweise benötigt.

## Sprechfarbe für benannte und aktuelle Figur

Im [Station-7-Test](https://github.com/nauen/adventure_studio/actions/runs/49422493604/artifacts/16824334555)
ändert der normale Editor „Actor Sprechfarbe“ vor zwei Textzeilen:
Die namentlich gewählte Technikerin spricht in Grün (Palette 4), die
als „Spielfigur“ gewählte Technikerin in Magenta (Palette 7).
Unverändertes ScummVM zeigt je 940 Textpixel in der erwarteten Farbe.
Beide Breiten exportieren bytegleich
(`589544b2c76c1fec08896585bb9f79669dd893e7d601b2402bf6e3273c0781a3`);
beide Enden und der Kontrollspielstand bleiben erhalten.

Der [klassische v6-Sprechpfad](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L3498-L3511)
verwendet bei einer Figur deren Sprechfarbe. Der Test belegt diese
normale Autorenfunktion, nicht die getrennte Ausführung der
Alias-Befehle `actorPrintColor` und `egoPrintColor`. Die Farbe einer
Raummeldung ohne Figur folgt einem anderen Pfad.
