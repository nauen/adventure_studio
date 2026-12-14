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

## Nachweis im normalen Studio

[Station 7 am Desktop, Handy und in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49273339611/artifacts/16744531534).
Der Wartungsroboter ergibt am selben Raumpunkt (288, 117) zuerst 1
und nach seiner Versetzung 0. Die Anzeige des gespeicherten
Ergebnisses stimmt in beiden Fällen pixelgenau mit der unabhängigen
Vergleichsanzeige überein. Das Projekt wurde normal gespeichert und
bei 430 px wieder geöffnet. Beide Exporte waren bytegleich, beide
Spielenden und der Kontrollspielstand blieben erhalten.
Die Auswahl „beliebige Figur“ ist im Modell und Quelltest belegt;
konkurrierende Figuren wurden noch nicht separat gespielt.
