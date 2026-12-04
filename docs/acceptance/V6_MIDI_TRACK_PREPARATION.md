# MIDI-Spuren vorbereiten und im Studio verwenden

Vorbereitungsbranch, noch keine Studio- oder Laufzeitabnahme.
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
gleichzusetzen. Der Studio-Zugang und die Ereignisliste fehlen noch.

Abnahme am bestehenden Station-Projekt: In der regulären
Musikoberfläche zwei hörbare Spuren samt Tempoinformation
zusammenführen, eine dritte Kontrollspur entfernen, Typ 0
herunterladen und die ausgewählte Variante über den vorhandenen
Raummusikpfad zuordnen. Speichern/erneut öffnen, exportieren und genau
diesen Browser-Export im unveränderten ScummVM hören. Die PCM-Aufnahme
muss beide gewünschten, zeitlich versetzten Tonmerkmale zeigen und
die entfernte Kontrollspur ausschließen; beide bestehenden Enden
bleiben spielbar. Die Vorbereitung ändert weder Gradio noch den
laufenden Geräte-Sound-Export.
