# Hintergrundabläufe auf laufenden Dialog abstimmen

Eine Sprachausgabe wartet im Studio bereits auf die eigene Zeile.
Ein unabhängiger Hintergrundablauf kann jetzt auf den gerade offenen
gemeinsamen Sprach-/Meldungskanal warten. Eine feste Sekundenzahl ist
nicht gleichwertig: Zeilen können je Sprache unterschiedlich lang sein.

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

## Nachweis im regulären Studio

In Station 7 zeigt das Statusfeld eine nichtmodale Raummeldung.
Ein separater Hintergrundablauf setzt eine sichtbare Raumfarbe erst,
wenn die Meldung endet. Wird der Ablauf während des Wartens gestoppt,
bleibt der Farbwechsel aus. Ohne aktive Meldung wartet der neue Schritt
nicht. Beide Station-7-Enden und der Kontrollspielstand bleiben erhalten.

- [Chrome: Desktop und 430 px, gespeichert, erneut geöffnet und bytegleich exportiert](https://github.com/nauen/adventure_studio/actions/runs/49136109124/artifacts/16685163083).
- [Unverändertes ScummVM: derselbe Browserexport, drei Fälle und beide Referenzenden](https://github.com/nauen/adventure_studio/actions/runs/49139481987/artifacts/16687610940).
- Der Modeltest prüft die einmalige native Warteanweisung und ungültige Wartepositionen.

Die Exportprüfung für klassische Stimmen mit gebundenem Wartepunkt
bleibt separat. Ein unabhängiger Warteablauf bei aufgezeichneten Stimmen
sowie die spielweite Nutzung sind noch nicht in ScummVM geprüft.
