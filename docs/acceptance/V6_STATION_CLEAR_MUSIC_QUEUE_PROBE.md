# Station 7: Vorgemerkte Musikeinsätze verwerfen

**[Im regulären Studio und in unverändertem ScummVM bestätigt](https://github.com/nauen/adventure_studio/actions/runs/48223489268/artifacts/16247057283).**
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

Der Nachweis verwendet aus Chrome gespeicherte Projektdaten und exakt
dieselben verlinkten Spielressourcen. Die beobachteten Zustände waren
(0,0) → (2,2) → (0,0) nach Escape → (2,0) nach erneutem Vormerken →
(2,0) nach beiden alten Marken → (1,0) an Schlag 18.
Audio-Gegenprobe: Das Grundthema lief weiter, nur der neue Einsatz
war hörbar. Beide bisherigen Endläufe und der unveränderte
Kontrollspielstand sind ebenfalls im Nachweis enthalten.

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
