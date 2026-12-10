# Sprechtext am Kopf oder an fester Stelle anzeigen

**Im regulären Studio nutzbar.** Gesprochene Zeilen und Gedanken
kennen bereits den Sprecher, normale Sprache und die Anzeige beim
Sprecher. Eine einzelne Zeile bewusst an einer festen Stelle im Bild zu
platzieren ist ein anderer Autorenfall als der vorhandene
Sprechtext-Offset im Figurenprofil. Beispiele sind ein Satz während
einer Kamerafahrt und eine Untertitelzeile außerhalb einer wichtigen
Animation. Die Sprachausgabe und die Figur bleiben dieselben.

## Normale Bedienung und Nativebene

- Bei „Gesprochene Zeile“ und „Gedanken einer Figur anzeigen“ wählen,
  ob der Text bei der Figur oder an einem festen Bildpunkt erscheint.
  Nur am festen Bildpunkt sind X/Y und Ausrichtung relevant.
  Alte Projekte ohne diese Einstellung behalten ihren bisherigen Export.
- Die tatsächliche Figur (oder die Spielfigur) spricht weiterhin.
  ScummC setzt für die feste Platzierung den Actor-/Ego-Kanal, nutzt
  die gemeinsame Positions- und Ausrichtungsfamilie und wartet wie
  bisher auf das Ende. Die Figurenfarbe bleibt bei einem echten
  Sprecher aus dem Figurenprofil; keine scheinbare Farbauswahl
  desselben Sloteffekts anzeigen.
- Bei einer Aufnahme weder die native VOC-Referenz noch Mundmarken
  ersetzen. Die bestehende klassische Sprachausgabe nutzt einen
  Compiler-Tag, den der neue Ausgabeweg unverändert übernehmen muss.
  Bei einem Gedanken Mundbewegung nur durch den vorhandenen
  Mumble-Schalter unterdrücken. Normales Ende und Escape stellen den
  bisherigen Standard wieder her; nicht am Ende jeder Zeile einen
  neuen Standard speichern.
- Die rechte Grenze erst im Formular freigeben, wenn sichtbar ist,
  ob der gemessene klassische Sprachpfad sie tatsächlich verwendet.

## Nachweis vor Produktintegration

Unverändertes ScummVM zeigt zuerst dieselbe Zeile am Kopf einer
Figur, dann an einer festen Position und danach wieder eine normale
Zeile am Kopf. Ein gleicher Vergleich für die Spielfigur. Mindestens
eine Szene wechselt tatsächlich Position oder Kamerabild, damit die
Anker unterscheidbar sind. Bestehende Aufnahme muss hörbar bleiben;
im Professor-Test eine klassische Zeile mit Mundmarken einschließen.
Den neuen Autorenweg im normalen Studio speichern, auf dem Handy
wieder öffnen, denselben Export bytegleich prüfen. Native
Sprechfarbe/Lebensdauer, Escape, beide betreffenden Enden und
Kontrollspielstand nicht durch Ersatzskripte ausklammern.

[ScummVM-Kanalwahl](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2808-L2832)
ordnet Actor und Ego derselben Ausgabegruppe zu, mit getrenntem
Sprecher-Begin. [Der native Parser](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3681-L3725)
unterscheidet feste Position, Kopf, Ausrichtung, rechte Grenze und
Mundbewegung. [Actor Talk](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L3450-L3525)
wählt bei einem realen Sprecher dessen Farbe, nicht eine frei neu
gesetzte Raummeldungsfarbe. Diese Hinweise und reine Ausgabe-Tests
ersetzen noch keinen echten Studio-/ScummVM-Lauf.

## Bestätigte Stock-Quellsonde

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48541998332/artifacts/16403967140)
zeigt beim selben exportierten Testprojekt (SHA-256
750f282bcc59d65f759a35999feee94f7f56caeed62ef8da9f657b23a11f4006)
den blauen Techniker-Text fest und zentriert ab X=442/Y=340 sowie den
magenta Spielertext fest und links ab X=514/Y=412. Die Technikerzeile
am Kopf liegt vor und nach den beiden festen Zeilen in derselben
Pixelgrenze ab X=352/Y=194. Der Test beobachtet die tatsächlichen
Schriftfarben, nicht allgemeine Änderungen am Raumbild. Er testet weder
den normalen Autorenweg noch Aufnahme und Mundmarken.


## Nachweis im regulären Studio

[Der echte Professor-Export](https://github.com/nauen/adventure_studio/actions/runs/48551271178/artifacts/16406459685) behält dieselbe VOC und drei
Mundmarken und zeichnet die vorhandene Zeile fest bei (24, 88).
Der normale Editor speichert die neue Position, öffnet dieselbe Datei
bei 430 px und liefert denselben Spiel-Export wie am Desktop.
Unverändertes ScummVM zeigt den neuen Textort, hörbare Sprache und die
mehrfach wechselnde Mundgrafik; Escape beendet die Zeile und beide
Professor-Endläufe bestehen. Zentrieren und Spielfigur haben zusätzlich
den oben genannten getrennten Quellnachweis, nicht alle Varianten dieses
aufgenommenen Browser-Exports.
