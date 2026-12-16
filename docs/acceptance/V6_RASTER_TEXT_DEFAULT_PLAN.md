# Wiederverwendbare Position für Bildtext

**Im normalen Studio und unveränderten ScummVM geprüft.**

Unter „Native Interaktionsabläufe“ legt „Bildtextvorgabe setzen“ Position,
Ausrichtung und bei Bedarf Farbe und rechten Rand für nachfolgende Bildtexte
fest. Der Schritt zeichnet selbst nichts. Ein Bildtext ohne eigene Angaben
verwendet die Vorgabe. Ein Bildtext mit eigener Position überschreibt sie nur
für diesen einen Schritt. Raummeldungen und gesprochene Zeilen bleiben
unverändert.

ScummC erzeugt `cursorPrintEnd()` für den getrennten Zeichenkanal.
[ScummVM v2.9.0](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2808-L2826)
führt Raummeldung und Sprechtext mit Kanal 0 und Bildtext mit Kanal 1 aus.
[End speichert die Vorgaben des aktiven Kanals](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3681-L3724).

## Gezielter Nachweis

- In Station 7 ausschließlich im normalen Editor eine Bildtextvorgabe
  und drei kurze Bildtexte anlegen: ohne eigene Angaben, mit eigener
  Position, dann wieder ohne Angaben. Eine vorhandene Raummeldung dient
  als unabhängige Kontrolle. Das gemeinsame Projekt speichern, am Handy
  erneut öffnen und beide Spiel-Exporte bytegleich vergleichen.
- Im unveränderten ScummVM Textpixel der drei Aufrufe vergleichen: erster
  und dritter verwenden dieselbe Vorgabe, der zweite sichtbar seinen
  eigenen Ort. Die Raummeldung erscheint unverändert; die beiden alten
  Enden und der Kontrollspielstand bleiben erhalten.

## Nachweis im normalen Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49306351594/artifacts/16761339627)
belegen das gespeicherte gemeinsame Projekt und identische Exporte nach
Wiederöffnen bei 430 Pixeln. Im Spiel zeichnet der erste Bildtext am
vorgegebenen Punkt (168, 52), der zweite an seiner eigenen Position (168,
94), der dritte wieder am ersten Punkt. Die Raummeldung bleibt bei (168,
22). Die Pixelmessung beobachtet in der jeweiligen Region 796, 840,
372 und 740 veränderte Pixel, in den jeweils anderen Regionen null.
Beide Station-7-Endläufe und der Kontrollspielstand bleiben erhalten.

- Beide Spiel-ZIPs: `60b7a79cd5cd4ee33bc4906f0fac39a4ad5bbbbc35327cc031d0abda647d66c8`
- `tentacle.000`: `4146ede8f5310b7379fc852268b1eb7443b55d0bd6f5ef0529cb1a59680b330b`
- `tentacle.001`: `51146c6121f0231629378777ca2e3ffdd691ba1020fc8f3501f9e1b0018bb226`

Andere Farb- und Randvorgaben sowie die Wiederherstellung der Vorgabe aus
einem Spielstand sind in diesem Versuch nicht gesondert geprüft.
