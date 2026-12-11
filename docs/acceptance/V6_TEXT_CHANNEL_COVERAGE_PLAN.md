# ScummC-Textfunktionen nach Autorenaufgabe prüfen

**Die rechte Textgrenze ist im regulären Studio abgenommen; keine vollständige Phase.** 40 der 42 ungeprüften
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

## Nachweis im regulären Studio

- [Professor: Desktop, 430 px und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48590753509/artifacts/16425499456).
  Der echte Dialog der Assistentin nutzt bei fester Position den rechten
  Textrand. Stock ScummVM zeigt drei gemessene Schriftzeilen:
  Die Aufnahme, zwei offene Mundphasen, Escape und die beiden
  bisherigen Professor-Enden sind bestätigt. Desktop und Handy
  exportieren bytegleich: `9c3ff6b39e9547655a679a9c762ad0d5ff1d2e13efe310483440c1a227d73c59`.
- [Station 7: gleiche Raummeldung mit und ohne Rand](https://github.com/nauen/adventure_studio/actions/runs/48593836284/artifacts/16427953739).
  Der bestehende Schritt wurde im normalen Formular bearbeitet, bei
  430 px wieder geöffnet und bytegleich exportiert. Bei gleichem Text
  und Startpunkt werden 3 statt 2
  Schriftzeilen gemessen; die nächste Meldung ohne Grenze darf weiter
  nach rechts laufen. Beide Station-7-Enden und Kontrollspielstand
  bleiben erhalten. SHA-256 `b4d9a5f8007e52a1f2ecccbdd4db7ac8486fdf8da2146298a92560b74565b944`.
- Dauerhafte Kanalvorgaben, echte Bildschirmfarbe für Figuren,
  die Spielfigur als separat gemessener Sprecher und andere
  Formate bleiben eigene Nachweise. Der Station-7-Test prüft das
  Bearbeiten einer vorhandenen Aktion, nicht die Auswahl eines neuen
  Aktionstyps in der großen Liste.

## Nächste Abnahme: vorhandene Sprecherwege statt neuer Schalter

**Quellen- und Generatortest, keine neue native Abnahme.** Eine sprechende
Spielfigur kann wie eine benannte Figur linksbündig an einer festen Position
mit rechtem Rand sprechen. Der Generator ändert nur den Sprecheraufruf
(`egoPrintBegin` statt `actorPrintBegin`); danach nutzt er dieselbe
Ausrichtung und Clip-Grenze. Auch [ScummVM v6](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2825-L2832)
übergibt beide Varianten an denselben Kanal. Den vorhandenen
[Spielfigur-Nachweis](V6_CURRENT_PLAYER_SPEECH.md) nicht als Clip-Beleg
zählen: er testete die zentrierte, unbegrenzte Zeile. Wenn der Bereich
nativ nachgeprüft wird, dafür dieselbe Zeile nach dem Spielerwechsel
links ausrichten und einmal mit und einmal ohne rechten Rand zeigen;
die folgende Zeile als Rückkehr zum unveränderten Verhalten messen.

**Sprechfarbe nicht als wirkungslosen Zeilenschalter duplizieren.**
Im klassischen v6-Pfad nimmt
[ScummVM für echte Sprecher die Farbe der Figur](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L3498-L3510),
nicht den vom gemeinsamen Textbefehl gesetzten Farbwert. Der normale
Studio-Schritt für [Sprechfarbe der Figur](V6_ACTOR_SPEECH_BEHAVIOR.md)
ist dafür der passende Weg. Sprecherlose Meldungen verwenden dagegen
den Farbwert des Kanals. Aus dem Quellenbefund folgt keine neue
Laufzeitabnahme und keine Aussage über andere Zielprofile.

**Textende nach Verhalten beurteilen.** Der vorhandene Schritt
[Gemeinsame Textvorgabe](V6_SHARED_TEXT_LAYOUT.md) speichert die
Vorgabe für Meldung und unvertonte Spielfigur. Ein eigener Abnahmetest
für den Bildtextkanal müsste zwei getrennt ausgelöste Bildtexte mit
einer dazwischen gesetzten Vorgabe vergleichen, nicht bloß End im
Kompilat zählen. Die vorhandenen Einzelzeilen und ihre Rücksetzung
bleiben bis dahin getrennte Nachweise.
