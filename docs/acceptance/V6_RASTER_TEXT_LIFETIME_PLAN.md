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

## Nachgewiesene Stock-Semantik

Die [native Quellsonde](https://github.com/nauen/adventure_studio/actions/runs/48503776667/artifacts/16382341481)
aktiviert beim zweiten Text dieselbe native Rasterausgabe ohne Einprägung.
Vor dem Neuzeichnen sind beide Texte sichtbar (400 und 840 Textpixel im
Vergleich zur jeweiligen Umgebung). Danach bleiben genau die ersten 400
sichtbar; beim zweiten ist der Raum wieder pixelgleich zur Ausgangslage.
Der Versuch injiziert nur das Flag im nativen Testquelltext und ist **noch
kein Nachweis für Bedienung, Projektpersistenz oder ein neues Studio-Feld**.

## Nachweis im regulären Studio

Beim Aktionstyp „Bildtext zeichnen“ die Option **Text im Raumbild behalten**
aktiv lassen oder abwählen. Die voreingestellte Einprägung und ältere
Projekte behalten ihr bisheriges Verhalten. Nur die ausdrücklich abgewählte
Option wird als zusätzliche Einstellung gespeichert.

[Die gemeinsame Chrome- und Stock-ScummVM-Prüfung](https://github.com/nauen/adventure_studio/actions/runs/48507167753/artifacts/16384298508)
bearbeitet die zweite Beschriftung im normalen Editor, speichert das Projekt
und öffnet es bei 430 px erneut. Desktop und Handy erzeugen bytegleiche
ZIP-Dateien (SHA-256 `341984536d247650259108ea9b1089729e742b2f4fbb905e0d0db16c64a7c9fe`).
Beide Texte sind vor dem Neuzeichnen sichtbar (400 und 840
abweichende Pixel in den Beobachtungsbereichen). Nach dem Lauf einer Figur
im selben Raum bleibt der eingeprägte Text erhalten; für den zweiten Text
sieht man wieder den Raumhintergrund (400 und 0 abweichende
Pixel). Beide bestehenden Station-7-Enden und der Kontrollspielstand
bleiben erhalten.
