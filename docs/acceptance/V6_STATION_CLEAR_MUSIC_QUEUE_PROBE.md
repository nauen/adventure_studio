# Station 7: Einen noch nicht gestarteten Musikeinsatz verwerfen

**Vorbereitung; die UI-Aktion ist noch nicht umgesetzt oder abgenommen.**
Der Autor verwirft vorgemerkte Musikbefehle im normalen
Interaktionseditor. Die laufende Musik wird dabei nicht ausgeschaltet.
Die Aktion betrifft sichtbar alle Vormerkungen und bietet keine
irreführende Auswahl einer einzelnen Spur.

[ScummC imClearQueue](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L724-L743)
führt auf die gemeinsame v6-Warteschlange. Im unveränderten
[ScummVM-Dispatcher](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/imuse.cpp#L992-L997)
wird nur diese Queue gelöscht. Die Statusmessung danach muss die
Löschung in derselben Reihenfolge sehen, normal und nach Escape.

## Spielbeweis

Das reguläre Studio speichert denselben Station-7-Export und öffnet ihn
bei 430 px wieder. Eine Musikspur spielt. Zwei weitere unterschiedliche
Stücke werden vorgemerkt (je 2); Verwerfen ergibt für beide 0. Die
laufende Spur bleibt nachweisbar hörbar. Ein neuer Auftrag der ersten
Zusatzspur nach dem Verwerfen liefert wieder 2 und fängt beim
vorgesehenen Marker tatsächlich an; die zweite Zusatzspur bleibt aus.
Beide ursprünglichen Enden und der Kontrollspielstand bleiben erhalten.
Diese Probe ersetzt keine allgemeine Queue-Abnahme: Speichern und Laden
einer noch offenen Queue und native Abfragen ihrer Werte bleiben separat.
