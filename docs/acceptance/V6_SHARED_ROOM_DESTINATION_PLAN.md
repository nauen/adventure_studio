# Gemeinsames Raumziel im laufenden Spiel umschalten

Ein gemeinsamer Ortsname soll mehrere Türen zum derzeit gültigen Ziel
führen können, etwa wenn zwei Zugänge nach einem Rätsel zusammen in eine
andere Werkstatt führen. Heute wird pro Tür ein fester Raum gespeichert
oder ein einzelner bedingter Übergang angelegt. Eine gemeinsame
Zielzuordnung fehlt.

## Native Probe vor dem Studio-Vertrag

Im [gepinnten Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L594-L596)
liefert `setPseudoRooms` Opcode 0xA1, Zielraum plus Liste. Das
[klassische v6-Laufzeitverhalten](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2310-L2322)
verarbeitet Adressen ab 128. Der [Raumwechsel](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/room.cpp#L139-L144)
belässt die logische ID in `VAR_ROOM`, lädt aber die tatsächliche
Raumressource aus der Zuordnung. Der
[Spielstand-Speicher](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/saveload.cpp#L1395-L1398)
behält die Tabelle bei. Daher eine Alias-ID nicht als gewöhnliche
Raum-ID behandeln und das Verhalten nicht anhand bloßer Quellzeilen
als fertig zählen.

1. Kleine, separate v6-Probe aus dem vorhandenen Leuchtturm: Zwei
   Eingänge folgen demselben Namen. A ist anfänglich aktiv, nach einem
   Bedienpult werden beide auf B umgelegt, eine unbeteiligte Tür bleibt
   unverändert. Stock ScummVM muss Bild, normales Eintreten, Rückweg und
   das umgelegte Ziel nach Laden bestätigen. Logische und geladene
   Raumnummer separat im Probebericht erfassen.
2. Prüfen, dass ein über den Namen erreichter Raum dieselben Objekt-
   und Figurenfunktionen ausführen kann. Bestehende Autorenpfade
   verwenden Vergleiche mit `VAR_ROOM` auch für dynamische Spielwerte
   und Figuren; eine synthetische Probe, die diese Logik nicht ausführt,
   reicht nicht als Produktbeweis.
3. Erst danach die kleinstmögliche normale Oberfläche: Ziel im
   vorhandenen Türformular als festen Raum oder benannten Raumweg
   wählen; im Interaktionsablauf den Raumweg auf ein vorhandenes Ziel
   stellen. Autoren tragen keine numerischen IDs ein. Kein Expertenmodus.
   Bestehende Projekte und Türen bleiben unverändert.

Nicht als Abdeckung zählen: Studio-Umleitung einzelner Türen, die
gemeinsame Spielstandszuordnung nicht abbildet. Ebenso keine künstlichen
Beschränkungen für Namen oder Eintrittsvarianten setzen, bevor der reale
Export- und Laufzeitvertrag am alten sowie am neuen Weg geprüft ist.

## Natives Ergebnis und Portierungsgrenze

[Unverändertes ScummVM 2.8.0](https://github.com/nauen/adventure_studio/actions/runs/48443497569/artifacts/16351244851)
bestätigt die Umschaltung 240: Werkstatt (Ressource 4) → Laternenraum
(Ressource 5). Nach Speichern, Rückschalten auf 4 und Laden liefert 240
wieder Ressource 5. Der gewöhnliche Eintritt in das feste Ziel bleibt
ein normaler Raumwechsel.

Beim bisherigen Standard-Eintritt schreibt das Studio den physischen
Raum in die Figur. Die Kamera folgt ihr und tritt erneut ein; beide
Eintritte wurden im Stock-Interpreter gezählt. Mit Platzierung in
`VAR_ROOM` statt der physischen Konstante bleibt der Alias bis in die
Figurenidentität erhalten, während `VAR_ROOM_RESOURCE` das echte Bild
liefert. Der native Eintritt an einem konkreten Objekt wird dann genau
einmal ausgeführt.

Daraus folgt: Den regulären Autorenweg erst freigeben, wenn Scripts
zwischen aktiver Figuren-/Weg-Identität und der physischen Raumressource
unterscheiden. Insbesondere NPCs, Raumwerte und Ein-/Austrittsauslöser
dürfen weder verschwinden noch zweimal laufen. Keine neue Prozent- oder
Pflichtabnahme aus dieser isolierten Probe ableiten.

## Nachweis im regulären Studio

[Browser- und ScummVM-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/48447540498/artifacts/16356061165): Gemeinsames Ziel benannt, zwei
vorhandene Ausgänge zugeordnet und die Umschaltaktion gespeichert.
Bei 430 px wieder geöffnet und bytegleich exportiert. Beide Türen
führen nach der Umschaltung zum Laternenraum, feste Rückwege bleiben
unverändert, und die Wiederherstellung führt wieder zur Werkstatt.
Beide bisherigen Spielenden bestehen.
