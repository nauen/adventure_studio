# Andere laufende Abläufe abbrechen und selbst fortfahren

Im normalen Interaktionseditor „Andere laufende Abläufe sofort beenden“
hinzufügen und die nächsten Schritte der eigenen Interaktion beibehalten.
Anders als beim Stopp eines einzelnen benannten Ablaufs betrifft dies alle
anderen laufenden nativen Skripte und führt deren Abbruchschritte nicht aus.
[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L997-L1000) und [ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L1112-L1119) unterscheiden den aktuellen
Skriptplatz ausdrücklich von den beendeten Plätzen.

## Nachweis im regulären Studio

Station 7 startet zwei getrennte Abläufe. Beide enden zunächst normal. Beim
zweiten Versuch endet keiner der beiden von selbst, während die auslösende
Interaktion ihren Folgeschritt ausführt. Danach lassen sich beide Abläufe
wieder starten und beenden. Das ist im [gespeicherten Autorenprojekt und
Originalexport](https://github.com/nauen/adventure_studio/actions/runs/48500561020/artifacts/16381625296) bei 430 px wieder geöffnet und bytegleich
exportiert. Der [native Prüflauf](https://github.com/nauen/adventure_studio/actions/runs/48500561020/artifacts/16381625296) bestätigt auch beide bisherigen
Spielenden und den unveränderten Kontrollspielstand. ZIP SHA-256: 1e705485f8ae8bf0442951db93bb21ea0d1ebfb681385f796a4e0bd1bd0b266d.
