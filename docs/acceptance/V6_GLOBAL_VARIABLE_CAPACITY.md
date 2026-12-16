# Station 7: Mehr als 128 globale Spielvariablen verwenden

Die bisherige 128er-Quote war eine Studioregel, keine Grenze von
ScummC. Der reguläre Interaktionseditor nutzt weiterhin **Spielvariable
setzen** und **Bedingung speichern**. Der Linker vergibt die tatsächlichen
14-Bit-Adressen, einschließlich reservierter und automatisch erzeugter
Symbole ([Adressbereich](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_target.c#L39-L47),
[Vergabe](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ns.c#L396-L432)); ein Namenskonflikt bleibt ein Fehler.
Das ist keine Zusage, den gesamten Adressraum mit Autorenvariablen füllen
zu können. Die getrennte Frage nach lokalen Escape-Snapshots bleibt offen.

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47682434867/artifacts/16001412232) legt in Station 7 die 129. Autorenvariable an,
verknüpft sie mit dem Schleusen-Zeitfenster und öffnet beides wieder.
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47681093828/artifacts/16001785217) spielt exakt diese Dateien:
Die Variable wird im Serviceraum gesetzt, wirkt später an der
Schleuse auch nach Laden desselben Spielstands, und beide bisherigen
Endläufe mit unverändertem Kontrollspielstand bleiben erhalten.
Der native Index enthält in diesem Export 403 globale Plätze
einschließlich der nicht vom Autor belegten Plätze.
