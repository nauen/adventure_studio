# ScummC-Textfunktionen nach Autorenaufgabe prüfen

**Vorbereitung, keine neue Abnahme.** 40 der 42 ungeprüften
Compiler-Namen gehören im aktuellen Abgleich zu Text/Ton. Sie sind
nicht 40 fehlende Studio-Werkzeuge. Jede Zeile bleibt nachvollziehbar,
aber die nächsten Prüfungen folgen sichtbaren Autorenaufgaben.

| Autorenaufgabe | Vorhanden | Nächster eigener Nachweis |
| --- | --- | --- |
| Sprechzeile und Gedanke an Figur oder Spielfigur binden | Native Sprecherwahl, Kopf/Position, Ton und Mundmarken. | Die vorhandenen Nachweise dem gemeinsamen Actor-/Ego-Kanal zuordnen. Eine Zeile in einem begrenzten Bildbereich automatisch umbrechen lassen; ohne Grenze denselben bisherigen Ablauf erhalten. |
| Raummeldung, Bildtext oder leise Testnotiz anzeigen | Normaler Meldungseditor, Bildtext mit rechter Begrenzung, Testmarke im Protokoll. | Rechte Begrenzung der gesprochenen Raummeldung separat messen. Bestehende Einprägung, Position und Farbe von Bildtext nicht als andere Aufgabe neu implementieren. |
| Textdarstellung für mehrere folgende Zeilen definieren und zurücksetzen | Jeder bestehende Einzelschritt verwendet temporäre Werte. | Separate, bewusst wiederverwendbare Anzeigevorgabe für unterstützte Kanäle untersuchen; Standard über Raumwechsel und Spielstand messen. Nicht still bei jeder Zeile überschreiben. |
| Eine Bestätigung anzeigen oder eine Diagnose protokollieren | Bestätigungsfenster mit Antwortwert sowie Testmarke sind vorhanden. | Bei Diagnose und Bestätigung keine wirkungslosen X/Y-, Umbrech- oder Mundbewegungsfelder hinzufügen; getrennt für jedes vereinbarte Original-/ScummVM-GUI-Profil belegen. |

## Quellgrenzen

- Der [gepinnte Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L27-L114)
  erzeugt gleichnamige Unterfunktionen für mehrere Kanäle. Die
  [Kanalwahl](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2808-L2832)
  verwendet für Actor und Ego denselben Slot; der Ego-Begin wählt die
  aktuell gesteuerte Figur, keine separat gestaltete Textfläche.
- [Begin und End](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3681-L3725)
  laden bzw. speichern Kanalvorgaben. Das ist keine zusätzliche Form
  der Textausgabe. End ist nur dann eigener Produktumfang, wenn ein
  Autor den Zustand nachweisbar für spätere Meldungen verwenden kann.
- [Sprechtext](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1009-L1018)
  verwendet die rechte Kante; bei klassischem DOS
  [berechnet ScummVM daraus Zeilenumbrüche](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1067-L1083).
  Bildtext hat einen [anderen Ausgabepfad](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1212-L1235);
  eine Übernahme seiner Clip-Wirkung ist kein Sprachbeleg.
- Der [Debug- und Systempfad](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L123-L168)
  nutzt Debug-Protokoll beziehungsweise pausierenden Dialog statt
  Bildschirmtext-Rendering. Diagnoseformatierung und Uhrzeit fürs
  Spiel nicht aus Parserzustand herleiten. Das historische `saveSound`
  unter derselben Matrixgruppe ist [eine Speicheroption](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3273-L3282),
  keine Ausgabeform.

## Nächster kleiner Produktvertrag

Im normalen Text-/Sprechschritt kann eine feste Position bei
Bedarf rechts begrenzt werden. Dieselbe Eingabe heißt für beide
„Rechte Textgrenze“; leer übernimmt das reguläre Verhalten. Nur die
passenden Kanalbefehle setzen; keine dauerhafte Änderung. Bestätigung,
Diagnose und Schriftparameter bleiben unberührt. Für eine vorhandene
Professor-VOC-Zeile und dieselbe Raummeldung mit/ohne Grenze jeweils
messbare Zeilenzahl und Pixelbereich prüfen. Die folgende unbegrenzte
Vergleichszeile darf sich nach regulärem Ende oder Escape nicht ändern.
Desktop und 430 px müssen dieselben Bytes exportieren. Die folgenden
kleinen Quellverträge werden erst mit der Umsetzung grün und gehören
nicht zum Raumnamen-PR.
