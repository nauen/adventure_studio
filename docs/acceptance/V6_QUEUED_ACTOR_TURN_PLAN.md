# Figur sichtbar drehen, statt den Blick sofort umzuschalten

**Vorbereitung.** Im normalen Editor gibt es bereits „Actor drehen“.
Die Aktion setzt die Blickrichtung unmittelbar. ScummC stellt zusätzlich
einen gestarteten Richtungswechsel bereit. Inszenierungen können damit
auf das Ende einer natürlichen Wendung warten, statt eine feste
Zeitverzögerung zu erfinden. Laufweg und Position sollen sich bei einem
reinen Drehen nicht ändern.

Der [v6-Handler][v6] unterscheidet den sofortigen Richtungswechsel vom
Auftrag zum Drehen. [Actor::turnToDirection][actor] übernimmt nur bei
erlaubten Drehungen eine Zielrichtung; die tatsächliche Richtung folgt
erst im Engine-Ablauf. Ein explizites Warten auf die Figur ist nicht
dasselbe wie ein Aufruf, der synchron die neue Richtung setzt.

Gezielter Stock-Test vor der normalen Editorarbeit: Figur nach Osten
stellen, einen West-Wechsel beauftragen, Richtung und Bewegungsstatus
im selben Skriptabschnitt lesen, auf die Figur warten, Richtung und
unveränderten Ort erneut bestätigen. Getrennt nachweisen, dass eine
temporäre Sperre das Drehen unterdrückt und sich anschließend die
direkte Aktion weiterhin sofort auswirkt. Keine neue Kamera- oder
Animationsverwaltung und kein Expertenmodus. Erst ein gewöhnlicher
gespeicherter Autorenweg belegt den Studio-Zugang.

[v6]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2348-L2362
[actor]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L1670-L1686
