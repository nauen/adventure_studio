# Station 7: Ein Hintergrundablauf merkt sich Spielwerte beim Start

**Produktabnahme offen.** Im normalen Editor für Hintergrundabläufe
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
[Der normale v6-Aufruf liest eine Argumentliste mit 25 Plätzen](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/script_v6.cpp#L936-L942).
Das ist keine Grenze für die Anzahl der Aktionen im Studio. Frei je
Aufruf gebundene Parameter, andere native Startvarianten und die Abdeckung
aller möglichen Ausdrucksformen sind nicht Bestandteil dieser Abnahme.
