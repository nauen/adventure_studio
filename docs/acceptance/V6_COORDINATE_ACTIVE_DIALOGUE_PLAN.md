# Hintergrundabläufe auf laufenden Dialog abstimmen

Vorbereitung für 2-V6, noch nicht implementiert. Eine Sprachausgabe
wartet im Studio bereits auf die eigene Zeile. Ein anderer regulärer
Hintergrundablauf kann aber nicht auf den gerade offenen gemeinsamen
Sprach-/Meldungskanal warten. Die alternative Sekundenzahl ist nicht
gleichwertig: Zeilen können je Sprache unterschiedlich lang sein.

**Ein normaler Schritt:** „Auf laufenden Dialog oder Meldung warten“
im vorhandenen Hintergrundablauf, ohne feste Dauer oder Sprecherwahl.
Ist beim Erreichen des Schritts nichts aktiv, läuft der Ablauf direkt
weiter. Er startet keine Sprache, wartet nicht auf eine künftige
Meldung und beendet keine Aufnahme. Ein raumlokaler Ablauf endet
weiter wie bisher beim Raumwechsel. Wartepunkte nicht für den
Stopphandler oder den bereits ablaufenden Raumausgang anbieten.
Keine neue Timeline und keine Detailabhängigkeit von einem Musikschlag.

[ScummC: waitForMessage](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h)
verwendet den nativen Wartezustand. In [ScummVM v6](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2640-L2694)
prüft er den gemeinsamen Nachrichtenstatus, nicht einen individuellen
Actor oder den Bildtextkanal. Bildtext, modales Dialogfenster und
getrennte digitale Soundeffekte nicht als erfasst darstellen. Der
native Zeichen-Wartepunkt `waitForAnimation` ist ein anderer Fall:
Er wartet auf ausstehendes Neuzeichnen im aktuellen Raum, nicht
auf ein beliebiges Animationsende.

## Kleine, unterscheidbare Abnahme

Professor: Eine vorhandene vertonte Zeile regulär starten. Ein
unabhängiger Ablauf, der während der gesprochenen Zeile bereits
erreicht ist, zeigt seinen Folgeschritt erst nach dem tatsächlichen
Ende. Eine kürzere Zeile oder übersprungene Ansicht macht ihn
entsprechend früher verfügbar; ohne aktive Meldung gibt es keine
künstliche Verzögerung. Den Hintergrundablauf während des Wartens
stoppen: keine spätere Fortsetzung. In beiden Browserbreiten
speichern, erneut öffnen und identisch exportieren. In unverändertem
ScummVM war das Ausgangssignal hörbar und der sichtbare
Folgeschritt erst danach da; die vorhandenen Professor-Enden
weiterhin nachweisen. Modeltest prüft die getrennte, einmalige
native Warteanweisung und ungültige Wartepositionen im Ablauf.
