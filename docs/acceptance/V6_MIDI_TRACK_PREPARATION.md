# MIDI-Spuren vorbereiten und im Studio verwenden

ScummC `midi` kann Ereignisse anzeigen, eine Spur entfernen,
mehrere Spuren zusammenführen und den Dateityp setzen.
[Originale Optionen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/midi.c#L41-L88)
· [Originale Zusammenführung](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_smf.c#L356-L409).

Der Prüfvertrag hält die ursprünglichen Spurindizes während der
Bearbeitung stabil. Beim Zusammenführen bleiben absolute Ticks, das
letzte Spur-Ende und nicht ausgewählte Spuren erhalten. Die
Originaldatei wird nicht überschrieben; die Variante ist eine
separate MIDI. Typ 0 braucht genau eine Spur. Eine Mischung
unabhängiger Typ-2-Sequenzen setzt einen ausdrücklich definierten
Zeitbezug voraus; sie ist nicht mit der normalen Typ-1-Mischung
gleichzusetzen. Spurliste, Ereignisdatei, Varianten-Download und Übernahme für die Raummusik liegen direkt im Studio.

**Abnahme im bestehenden Station-Projekt:** [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47237517775/artifacts/15790150083) belegt
Spur 0 und 1 zusammenführen, Spur 2 entfernen, das Ergebnis als Typ 0
herunterladen und ohne externe Bearbeitung der Musik in Control
zuweisen. Das Projekt wurde gespeichert, erneut geöffnet und
exportiert; die MIDI-Bytes liegen exakt im verlinkten Spiel.

[Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47239209267/artifacts/15791266451) spielte genau dieses Browser-Spiel: Beide
Tonmerkmale erschienen mit 0,75 s Abstand, die entfernte Spur blieb
stumm. Der bisherige Spielablauf und beide Originalenden, auch nach
Speichern/Laden, bestanden mit Exitcode 0. Andere Typ- und
Spurkombinationen sind damit nicht pauschal abgenommen.
