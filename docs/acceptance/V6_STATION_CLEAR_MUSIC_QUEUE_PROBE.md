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

### Relevante Queue-Abfragen getrennt nachweisen

Vor dem Verwerfen zeigt die normale Aktion zum Erfassen eines Spielwerts
die **Anzahl** der bestätigten Trigger, danach 0. Das ist nicht die Zahl
der wartenden Befehle im Block. Für den ältesten Trigger müssen Stück und
Marke getrennt geprüft werden: In
[query_queue](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/imuse.cpp#L1192-L1206)
liest Abfrage 1 Feld 1, Abfrage 2 Feld 2. Der
[tatsächliche Schreibpfad](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/imuse.cpp#L1224-L1245)
schreibt dort Stück-ID und Marker-ID. Die nebenstehenden Kommentare
„type“ und „sound“ sind daher keine Grundlage für UI-Namen.
Bei leerer Queue liefern diese beiden Abfragen unterschiedlich −1 und
255. Diese Werte nicht als echtes Stück oder echte 7-Bit-Marke ausgeben.
Das Spiel muss den ersten und zweiten Auftrag unterscheiden können, und
nach dem Verwerfen darf keine alte ID im gespeicherten Spielwert stehen.
