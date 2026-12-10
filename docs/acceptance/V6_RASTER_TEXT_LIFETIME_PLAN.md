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
