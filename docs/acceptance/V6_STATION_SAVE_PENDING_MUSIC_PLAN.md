# Station 7: Wartende Musikeinsätze nach dem Laden fortsetzen

**Vorbereitung, keine Abnahme.** Dieselbe regulär im Studio bearbeitete
Station-7-Datei und das bereits verifizierte Browser-ZIP der
[Queue-Abfragen](V6_STATION_INSPECT_MUSIC_QUEUE_PROBE.md) wiederverwenden.
Nicht erneut exportieren oder einen Spielstand vorbauen.

[Stock ScummVM v2.9.0](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/imuse.cpp#L395-L427)
serialisiert beide Queue-Indizes, die Triggeranzahl, alle Ringpuffereinträge
und aktive Player. Das ist eine native Fähigkeit, aber noch kein Beleg
dafür, dass genau der aktuelle Adventure-Studio-Export an derselben Stelle
fortsetzt. Kein zusätzlicher Generator-Speichermechanismus ohne belegte Lücke.

Die Probe liest zwei offene Trigger mit unterschiedlichen Quellen/Marken,
öffnet das sichtbare Speichermenü noch vor der ersten Marke und legt Slot 1
im originalen Interpreter an. Ein neuer ScummVM-Prozess lädt den unveränderten
Slot mit demselben Export. Die sichtbaren Bedingungen müssen den ersten
Eintrag zunächst als wartend erkennen, danach ausschließlich den zweiten.
Die Spieleraktion „Verwerfen“ muss anschließend die drei Leerwerte liefern.
Laden und Verwerfen dürfen den gespeicherten Slot nicht verändern.

Der neue Prüflauf ist separat; beide ursprünglichen Enden bleiben durch den
bereits erforderlichen Spielbeweis des identischen ZIP abgesichert. Ein
Timingfehler des Beobachters oder ein nicht geöffnetes Menü ist kein
Formatgrenzenbeleg.
