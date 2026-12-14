# Wiederverwendbare Position für Bildtext

**Vorbereitung: Speichern und Quelltextexport geprüft; Browser und Spiel offen.**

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
