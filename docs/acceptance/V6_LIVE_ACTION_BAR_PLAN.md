# Die Aktionsleiste im laufenden Spiel umgestalten

Ein Rätsel darf vorübergehend andere Aktionen anbieten und deren Texte
oder Bilder wechseln. Autorinnen und Autoren wählen weiterhin eine
vorhandene Spielaktion im normalen Interaktions-Editor. Die vorhandenen
Aktionen für Sperren, Ausblenden und Menüsätze bleiben getrennt: Sie
sichern Zustände, entfernen aber nicht unbedingt den aktiven Platz.

## Kleinster vollständiger Ablauf

- Eine eigene Spielaktion aus dem aktuellen Menü entfernen und aus
  der Projektdefinition wieder einsetzen. „Ausblenden“ nicht als
  „Entfernen“ zählen. Andere Verben, ihre Tastenkürzel und der aktuelle
  Auswahlzustand bleiben erhalten. Ist die entfernte Aktion ausgewählt,
  fällt die Aktionszeile auf den normalen Leerlauf zurück.
- Im gleichen Werkzeug sichtbare Beschriftung, Symbol und Anker
  (links/zentriert) ändern, dann über normale Spielaktion und Taste
  prüfen. Einen gespeicherten Spielwert nur über den vorhandenen
  Text-/Wertpfad einfügen, keinen Rohstring oder Scriptmodus einführen.
- Die normale Vorschau in der Leiste zeigt den fertigen Text oder das
  Bild. Hintergrundfarbe nur dort anbieten, wo sie sich im nativen
  sichtbaren Autorenfall auswirkt; nicht bloß ein Register belegen.

## Was bereits vorhanden ist und was zu belegen bleibt

[Der gepinnte v6-Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp)
trennt die Operationen: delete gibt den Slot frei; off hält den Slot;
image liest das Bild im physischen aktuellen Raum; image-in-room
nimmt den Raum ausdrücklich an. Name-from-string liest eine native
String-ID, während die vorhandene Textbeschriftung ein Literal
schreibt. Center gilt für die native Textankerberechnung, nicht
für die acht-Pixel-Ausrichtung eines Symbols. Für diese Unterscheidungen
zählen sichtbarer Klickbereich und Verhalten im Spiel, nicht der
Name eines Compilerbefehls.

Die bestehende Aktionszeile wird in Road mit `verbCenter` eingerichtet
und bleibt auch bei eigenen Aktionen sichtbar. Das ist kein Beleg, dass
man eine beliebige eigene Aktion im Studio zentrieren kann.
`setVerbNameString(0)` räumt in Road ungenutzte Inventarplätze auf.
Das ist kein Nachweis dynamischer Autorenbeschriftung. Die statisch
zugewiesenen Bildaktionen nutzen `setVerbObject`; den Fall „aktuelles
Raumobjekt als sichtbares Aktionssymbol übernehmen“ separat nachweisen.

## Gezielte Abnahme

In Station 7 stellt der Spielende die Aktion „Scannen“ erst bereit,
entfernt sie und setzt sie wieder ein. Maus und Taste wirken jeweils
genau dann, wenn die Aktion im aktiven Satz steht. Eine zweite Aktion
behält in allen Zuständen Klickbereich und Taste. Eine neue Farbe oder
Beschriftung des aktiven Modus unterbricht weder die normalen Raumwechsel
noch beide Enden. Speicherung, Wiederöffnung bei 430 px und bytegleicher
Export bleiben Voraussetzung. Weitere optische Varianten erst nach
diesem Grundpfad.

## Nachweis: Eine eigene Spielaktion entfernen und zurückholen

Im normalen Interaktionseditor angelegt, gespeichert und bei 430 px
wieder geöffnet. Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48456980343/artifacts/16359197916) enthält bytegleiche Desktop-
und Handy-Exporte und prüft das verlinkte `killVerb` (0x9E83).
Unverändertes ScummVM bestätigt in Station 7 das Entfernen, die
wirkungslosen Klicks und Tasten währenddessen, eine weiterhin nutzbare
zweite Aktion, den Raumwechsel ohne Wiederauftauchen und das
Wiedereinsetzen mit ursprünglichem Klick und Kürzel. Beide bisherigen
Enden und der Kontrollspielstand bleiben erhalten. Die Aktion bleibt als
Definition im Projekt erhalten.
