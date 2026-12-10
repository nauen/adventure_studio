# Vorübergehender oder eingeprägter Bildtext

Im bestehenden normalen Werkzeug „Bildtext zeichnen“ entscheidet der
Autor, ob die Beschriftung in den Bildhintergrund eingeprägt wird oder
nur sichtbar bleibt, bis dieser Bereich im selben Raum neu gezeichnet wird.
Das ist eine sichtbare Wirkung und keine zusätzliche Schriftauswahl.

Der klassische Rasterkanal
[zeichnet in den Hintergrundpuffer nur bei ausgeschaltetem no_talk_anim](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1337-L1357).
Die [Unterfunktion von cursorPrintMumble](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3701-L3708)
setzt gerade dieses Flag; bei Rastertext geht es nicht um Mundanimation.
Bisher gespeicherter Bildtext bleibt unverändert eingeprägt.

Der vorbereitete Station-7-Zeuge zeigt zuerst zwei echte Beschriftungen
und lässt eine Figur im selben Raum über beide Bereiche laufen. Ihr
Neuzeichnen entfernt nur den ausdrücklich vorübergehenden Text.
Desktop und Handy sollen dasselbe gespeicherte Spielpaket ausgeben;
beide bisherigen Endläufe bleiben Kontrollpfade. Noch kein neuer
Autoren- oder Laufzeitnachweis.

## Nachgewiesene Stock-Semantik

Die [native Quellsonde](https://github.com/nauen/adventure_studio/actions/runs/48503776667/artifacts/16382341481)
aktiviert beim zweiten Text dieselbe native Rasterausgabe ohne Einprägung.
Vor dem Neuzeichnen sind beide Texte sichtbar (400 und 840 Textpixel im
Vergleich zur jeweiligen Umgebung). Danach bleiben genau die ersten 400
sichtbar; beim zweiten ist der Raum wieder pixelgleich zur Ausgangslage.
Der Versuch injiziert nur das Flag im nativen Testquelltext und ist **noch
kein Nachweis für Bedienung, Projektpersistenz oder ein neues Studio-Feld**.
