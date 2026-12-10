# Figur sichtbar drehen, statt den Blick sofort umzuschalten

**Im regulären Editor nutzbar.** Im normalen Editor gibt es bereits „Actor drehen“.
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

## Nachgewiesene Stock-Semantik

[Die getrennte ScummVM-Sonde](https://github.com/nauen/adventure_studio/actions/runs/48528684723/artifacts/16397208467)
bestätigt den Wechsel vom Osten zum Westen erst nach dem Warten.
Direkt hinter dem Wendebefehl ist Osten noch aktiv und der
Bewegungszustand gesetzt. Eine Sperre unterdrückt die Rückwendung,
die unmittelbare Aktion richtet die Figur nach dem Freigeben noch im
selben Skriptabschnitt wieder nach Osten aus. Koordinaten bleiben in
allen gemessenen Abschnitten identisch. Dieses Artefakt ist nur der
native Beleg, keine gewöhnliche Editorabnahme.

Für den normalen Autorenweg: den sichtbaren Richtungswähler
wiederverwenden, „sofort ausrichten“ und „Wendung starten“ ausdrücklich
unterscheiden. Eine Figur kann beim Zurückweichen die Ausrichtung
beibehalten; eine spätere Freigabe lässt neue Drehaufträge wieder zu.
Karten zum Warten auf die Figur gehören in denselben Ablauf. Beim
Überspringen darf ein bereits erreichter Blick nicht auf eine
stale Bewegung zurückspringen. Separat beobachten, ob klassische
Walkboxen und Richtungsbilder weitere Winkeleingaben sinnvoll
unterscheiden, bevor freie Eingabewerte als unterstützt gelten.


## Nachweis im regulären Studio

[Der Browserlauf](https://github.com/nauen/adventure_studio/actions/runs/48531615243/artifacts/16399609743) speichert die Wendung, temporäre
Drehsperre und ihre Freigabe über das gewöhnliche Aktionsformular.
Wiederöffnen bei 430 px ergibt denselben ZIP-Export wie Desktop
(SHA-256 bcdcb7a62d3c2c3a6526ee40576d80c279710f043d48e6011d4b4b79b8c027b7).
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48531615243/artifacts/16399609743) erreicht aus diesem Export Westen,
behält bei der gesperrten Rückwendung Westen und erreicht nach
Freigabe und Warten wieder Osten. Beide bisherigen Station-7-Endläufe
und der Kontrollspielstand bleiben. Die genaue Wirkung innerhalb
desselben Skriptabschnitts stammt aus der getrennten Stock-Sonde oben.
