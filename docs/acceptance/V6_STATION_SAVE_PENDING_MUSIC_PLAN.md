# Station 7: Wartende Musikeinsätze nach dem Laden fortsetzen

**[In unverändertem ScummVM bestätigt.](https://github.com/nauen/adventure_studio/actions/runs/48234564888/artifacts/16252425659)** Dieselbe regulär im Studio bearbeitete
Station-7-Datei und das bereits verifizierte Browser-ZIP der
[Queue-Abfragen](V6_STATION_INSPECT_MUSIC_QUEUE_PROBE.md) wiederverwenden.
Nicht erneut exportieren oder einen Spielstand vorbauen.

[Stock ScummVM v2.9.0](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/imuse.cpp#L395-L427)
serialisiert beide Queue-Indizes, die Triggeranzahl, alle Ringpuffereinträge
und aktive Player. Der Nachweis unten zeigt dieselbe Fähigkeit am aktuellen Adventure-Studio-Export.
Kein zusätzlicher Generator-Speichermechanismus nötig.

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


## Befund am identischen Export

Der echte Slot enthielt beide offenen Einträge (2,1,0) und ein neuer
ScummVM-Prozess las genau dieselben drei Werte. Nach der ersten Marke
blieb nur die zweite Vormerkung (1,2,1); Verwerfen lieferte (0,−1,255).
Das zunächst stumme Ziel war nach der Marke hörbar (normierter
PCM-Messwert <1 vor und >3400 nach dem Start). Die Prüfsumme des Slots
war danach unverändert. Die bereits bestätigten Endläufe des bytegleichen
Browser-ZIP wurden nicht neu ausgeführt. Andere Geräteprofile und
Save/Load-Kontexte bleiben separat.
