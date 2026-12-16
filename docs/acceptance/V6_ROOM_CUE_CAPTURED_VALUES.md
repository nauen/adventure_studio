# Station 7: Ein Hintergrundablauf merkt sich Spielwerte beim Start

**Dieser reguläre Autorenablauf ist abgenommen.** Im normalen Editor für Hintergrundabläufe
soll dieselbe Wartungsabfrage von mehreren Interaktionen gestartet werden.
Ein als „Spielwert vom Ablaufstart übernehmen“ gewählter Schritt übernimmt
später den zum Start gültigen Wert. „Wert übernehmen“ liest den aktuellen
Wert dagegen erst bei Ausführung des Schritts. Ein bereits laufender
Ablauf wird beim nächsten Auslösen nicht neu gestartet.

## Abnahme

1. Im vorhandenen Station-Projekt im normalen Hintergrundablauf **Wartungsabfrage**
   nach dem Wartepunkt ProbeInput als gemerkten Startwert und ProbeResult als
   Ziel wählen. Das Studio-Projekt speichern, bei schmaler Ansicht frisch
   wieder öffnen und denselben Stand regulär exportieren.
2. In unverändertem ScummVM starten zwei vorhandene Bedienpultaktionen
   denselben Ablauf. Pull startet ihn bei 7. Open stellt während des
   Wartens 41 ein, startet den laufenden Ablauf aber nicht neu. Der spätere
   Hinweis muss 7 anzeigen. Ein neuer Aufruf gibt anschließend 41 aus.
3. Der Kontrollspielstand und beide bisherigen Station‑7-Endläufe müssen
   im identischen Export erhalten bleiben. Ein Projekt ohne gemerkte
   Eingaben behält den bisherigen parameterlosen Aufruf.
4. Unterschiedliche Eingaben belegen unterschiedliche native lokale
   Plätze; wiederholtes Verwenden derselben Quelle belegt keinen weiteren.
   Automatische Startarten müssen die aktuellen Werte ebenso übergeben;
   das Stoppen außerhalb des laufenden Skripts liest keine lokalen Plätze.

[Quellprobe in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48095108913/artifacts/16183907685):
Das Kontrollspiel las beim Abschluss bereits 41. Das gezielt für die
Quellprobe gelinkte Spiel mit lokalem Skriptwert lieferte beim ersten Aufruf
7 und beim nächsten 41. Die Änderung des Ausgangswerts wurde in beiden
Spielen nach rund 0,38 s beobachtet, vor Ablauf der vier Sekunden.
Diese Probe belegt die native Semantik, noch keinen Studio-Autorenablauf.

[ScummC übergibt die Argumente anhand des normalen Skriptaufrufs](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1699-L1732).
[ScummVM liest beim normalen v6-Aufruf bis zu 25 Argumentplätze](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/script_v6.cpp#L936-L942).
Der [mitgelieferte ScummC-v6-Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_target.c#L40-L52)
kann für einen solchen Ablauf aber nur die lokalen Adressen 0x4000 bis
0x400F belegen. Die Gegenprobe scheiterte ab Adresse 0x4010: höchstens
16 verschiedene Werte je Ablauf, nicht 16 Aktionen. Das ist die Grenze
dieses Compilers, keine aus dem größeren Interpreterpuffer abgeleitete
Studio-Grenze. [Je manuellem Startschritt eine feste Zahl oder einen verfügbaren Spielwert wählen](V6_ROOM_CUE_CALL_ARGUMENTS_PLAN.md#nachweis-im-regulären-studio) ist separat belegt. Weitere native Startvarianten und Ausdrucksformen bleiben offen.

## Beleg im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48100156366/artifacts/16187705037) haben denselben
regulären Export geprüft. Im bestehenden Formular wurde der gemerkte
Spielwert angelegt, gespeichert und bei 430 px erneut geöffnet. In
ScummVM wechselte die Quelle nach 0,374 s auf 41; der bereits laufende
Ablauf verwendete trotzdem 7. Erst der nächste Aufruf verwendete 41.
Beide bisherigen Endläufe und der Kontrollspielstand blieben erhalten.
Der gesonderte Compilerlauf linkte den Spielstart mit Eingabewert und
den Eintrittsablauf mit 16 Werten; das ist kein Spielnachweis für diese
automatischen Auslösungen.
