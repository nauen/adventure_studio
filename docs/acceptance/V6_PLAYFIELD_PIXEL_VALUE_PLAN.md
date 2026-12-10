# Eine sichtbare Spielfeldfarbe als Wert im Rätsel lesen

Ein Scanner soll auf das gerade sichtbare Symbol reagieren. Autorinnen
und Autoren wählen dazu einen Bildschirm-Punkt und eine Spielvariable.
Vorhandene Bedingungen interpretieren den gespeicherten **Palettenindex**,
nicht einen RGB-Farbwert. Das liest ein tatsächlich gezeichnetes Pixel
statt der statischen Raumgrafik.

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L860-L861)
  exportiert die reguläre zweistellige Pixelabfrage über Kernel 113.
  [ScummVM v6](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3085-L3104)
  liest aus dem aktuellen **Haupt-Spielfeld**. Der Bereich für
  Spielverben und Dialogleisten ist dabei kein Raumhintergrund.
  Für ein verschobenes Spielfeld den sichtbaren Y-Punkt zuerst in einen
  Zeilenindex der Spielfläche umrechnen. Nur Punkte innerhalb der
  tatsächlich sichtbaren Fläche zulassen.
- Den normalen Weg für „Spielwert speichern“ und seine Zielauswahl
  wiederverwenden. Keinen neuen Skriptmodus einführen. Die historische
  Compiler-Signatur `unknownE1` nicht als zweite Autorenfunktion zählen.
- In Station 7 ein Signal erst im Spiel zeichnen und denselben
  Punkt davor und danach in eine Spielvariable lesen. Das Prüfrätsel
  unterscheidet den Vordergrund vom ursprünglichen Raumhintergrund.
  Auf dem Handy wieder öffnen und denselben Export nativ abspielen.
  Die beiden bestehenden Enden und der Kontrollspielstand bleiben erhalten.

## Nachweis im regulären Studio

Bildpunkt und Zielwert im normalen Interaktionseditor gespeichert und
bei 430 px wieder geöffnet. Unverändertes ScummVM liest in Station 7 am
Punkt (110, 82) zunächst den Palettenindex 10. Das Spiel zeichnet dann
eine Fläche an dieser Stelle; beim nächsten Ablesen liefert **derselbe
Punkt** den Index 7. Zwei Meldungen mit bekannten Werten belegen die
Messung im Spiel statt in der statischen Raumgrafik.

Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48460397325/artifacts/16362520014) enthält das gespeicherte Projekt, die bytegleichen
Desktop-/Handy-Exporte und die beiden bisherigen Enden samt unverändertem
Kontrollspielstand. Eine verschobene Spielfläche und der Escape-Pfad sind
im Modell geprüft, nicht Teil dieses nativen Spieltests.
