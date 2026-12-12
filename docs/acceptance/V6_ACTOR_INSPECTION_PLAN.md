# Figurenposition im Testspiel prüfen

**Im normalen Testspiel und unveränderten ScummVM nachgewiesen.**
Einen vorhandenen
Interaktionsablauf auswählen, dann unter „Testspiel prüfen“ die Figur
mit X/Y oder „in Bewegung“ als Messwert wählen. Mehrere zusammengehörige
Werte bleiben ein einzelner Testpunkt mit einem Vorher-/Nachher-Protokoll.
Keine zusätzliche Spielvariable, keine zusätzliche Spielaktion und keine
Messmarken im normalen Export.

Die Koordinaten beziehen sich auf den Raum der Figur, nicht auf den
Bildschirmausschnitt. [Im klassischen Interpreter](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L1625-L1655)
lesen die vorhandenen X-/Y-Abfragen die echte Position des Actors.
[Die Bewegungsabfrage](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1777-L1780)
liefert einen internen Bewegungswert; im Studio wird nur „ja“ oder „nein“
angezeigt, kein interner Zahlenwert oder unbewiesener Animationszustand.

## Nachweis

[Station 7 am Desktop, Handy und in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48938019233/artifacts/16601676679).
Im Dienstgang wechselt die Technikerin von (32, 85) nach (84, 105);
der Roboter bleibt auf X=288. Beim nicht wartenden Lauf wechselt der
Messwert zu „ja“, beim abgewarteten Lauf zeigt er „nein“ und X=103.
Nach der Pause geht das Testspiel weiter. Der Log-Import zeigt die
benannten Vorher-/Nachher-Werte im normalen Studio.

Der normale Export ist an Desktop und Handy bytegleich und enthält
keine Messmarken; beide Station-7-Enden und der Kontrollspielstand
bleiben erhalten. Das belegt keine Animationserkennung und keine
Bewegung außerhalb des geladenen Raums.
