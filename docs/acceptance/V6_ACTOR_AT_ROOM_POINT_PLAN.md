# In einem Rätsel prüfen, welche Figur am Raumpunkt getroffen wird

Eine Interaktion kann den vorhandenen ScummVM-Figurentreffer jetzt
unabhängig von einem Gespräch auswerten. Im normalen Interaktionseditor
„Figur an Raumpunkt prüfen“ auswählen, den Punkt im Raum und optional
eine benannte Figur festlegen und das Ergebnis als Spielwert speichern:
1 bei Treffer der gewählten (oder einer beliebigen) Figur, sonst 0.
Andere Aktionen oder Rätselbedingungen können denselben Wert verwenden.

[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L585-L586)
und [ScummVM v6](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2495-L2500)
verwenden den aktuellen Figurentreffer. Der
[Interpreter](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L2111-L2144)
verwendet 8-Pixel-Streifen, sichtbare Figurengrenzen und die
Anklickbarkeit; dies ist keine pixelgenaue Kostümmaske und keine
Abfrage, wo eine Figur mit den Füßen steht. Mehrere Treffer löst die
Engine nach ihrer nativen Reihenfolge auf.

Noch zu prüfen: normaler Editor, erneutes Öffnen am Handy,
bytegleicher Export und beobachtetes 0/1 am selben Punkt mit
wegbewegter und zurückgekehrter Figur. Gegenprobe: eine andere Figur
bleibt für den benannten Treffer 0, zählt aber bei „beliebige Figur“
als 1. Referenzenden und Kontrollspielstand bleiben erhalten.
