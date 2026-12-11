# Gespeicherten Text in einer Raummeldung verwenden

Spielabläufe können bereits
einen Textwert speichern und damit ein Spielverb beschriften. Ein
Autor soll denselben Text auch in einer Raummeldung ausgeben können:
Beispielsweise speichert ein Maschinenschalter den aktuellen
Wartungsstatus, und die Statusanzeige liest ihn erst beim Anzeigen.

In der vorhandenen Aktion **Raummeldung anzeigen** den normalen optionalen
Wert auswählen: Zahlen und benannte Texte in derselben Auswahl, klar
beschriftet. Der feste Text davor und danach sowie Position und
Darstellung bleiben erhalten. Eine noch nicht belegte Textressource
ergänzt keinen Text; der feste Teil bleibt. Kein neuer Texteditor,
kein Expertenmodus und keine frei eingegebene Compiler-Syntax.

Der [ScummC-Lexer](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_lexer.c#L137-L159)
erzeugt die native String-Ersetzung. [Stock ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1748-L1791)
liest den gerade referenzierten String zum Anzeigezeitpunkt. Für die
bestehenden Textwerte sind bis zu 269 Zeichenbytes reserviert, innerhalb
des 511-Byte-Nachrichtenpuffers. Zahlen und gewöhnlicher Text behalten
ihren bisherigen Pfad. Keine Übertragung auf Schrift, Sprechtext oder
Druckkanäle, die mit dieser Abnahme nicht geprüft werden.

**Prüfplan.** In Station 7 eine normale Statusmeldung mit diesem Feld
speichern, bei 430 Pixeln wieder öffnen und Desktop-/Handy-Exporte
bytegleich erzeugen. Das unveränderte ScummVM muss vor dem ersten
Befüllen sowie für zwei verschiedene gespeicherte Inhalte dieselben
sichtbaren Meldungen wie die festen Gegenproben zeigen. Ein Prozentzeichen
im festen Präfix und im eingefügten Text bleibt wörtlich. Beide bisherigen
Spielenden und der Kontrollspielstand bleiben erhalten.


## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48752717897/artifacts/16504669862):
Das normale Meldungsformular in Station 7 speichert den gewählten
Textwert und zeigt ihn nach Wiederöffnung bei 430 Pixeln wieder an.
Der Desktop- und Handy-Export sind bytegleich (SHA-256
`e89ca853f582e09940b012c1cca173773a339be653c5052cedb03062b7435640`).

Im unveränderten ScummVM stimmen die drei sichtbaren Zustände pixelgenau
mit den festen Gegenproben überein: ohne gesetzten Wert, nach der ersten
Zuweisung und nach einem Wechsel. Prozentzeichen im festen Teil und im
eingefügten Wert bleiben wörtlich. Beide bisherigen Spielenden und der
Kontrollspielstand bleiben erhalten. Nicht Teil dieses Nachweises ist
das ausdrückliche Löschen eines Werts nach einer früheren Zuweisung.
