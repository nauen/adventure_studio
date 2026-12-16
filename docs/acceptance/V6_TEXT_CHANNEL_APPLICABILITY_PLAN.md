# Welche Texteinstellungen im v6-Ziel tatsächlich wirken

**Quell- und Laufzeitprüfung abgeschlossen; keine neue Studio-Funktion.**
Die ScummC-Printfamilien teilen Deklarationen für Position, Farbe,
Ausrichtung, Begrenzung, Sprechbewegung und Vorgaben. Daraus folgt nicht,
dass jeder Ausgabekanal diese Werte verwendet. Autoren sollen in
„Bestätigung“ und „Testmarke“ keine scheinbar wirksamen Optionen vorfinden.

- [Gepinnte ScummC-Makros](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L28-L132)
  erzeugen dieselben Unterbefehle für mehrere Kanäle.
- [ScummVM-Registrierung und Ausgabe](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L106-L169):
  Normale Debugtexte gehen in das Debugprotokoll; der Systemkanal
  öffnet einen Dialog. Beide sind von sichtbarer Raummeldung,
  Figurentext und direkt gezeichnetem Bildtext zu unterscheiden. Der
  klassische Bestätigungsdialog verwendet die GUI-Palette; die ältere
  v4-Ausgabe darf daher nicht als v6-Autorenoption übernommen werden.
- Ein Kontrollspiel schreibt eine reine Testmarke und zeigt eine
  Bestätigung. Das zweite verwendet dieselben Texte, speichert aber
  andere native Layoutregister und lädt diese vor der Ausgabe erneut.
  In beiden Spielen muss dieselbe Zeile im echten Log erscheinen und
  dieselbe Bestätigung bis zur gleichen Eingabe sichtbar bleiben.
  Nur die gebauten Diagnoseartefakte werden für diesen Vergleich
  instrumentiert; das normale Studio und der Standardexport bleiben
  unverändert.
- Abzugrenzen: Die tatsächlichen Textvorgaben für Figurensprechen und
  direkt gezeichnete Texte sind eigene Autorenfähigkeiten, ebenso ein
  per Debugkanal kodierter Ton. Der Vergleich behauptet hierfür
  weder Abdeckung noch Unwirksamkeit.


## Beobachtung im Zielprofil

[Der echte ScummC-/ScummVM-Vergleich](https://github.com/nauen/adventure_studio/actions/runs/48615013434/artifacts/16438950296)
zeigt bei zwei verschiedenen Spielarchiven dieselben 896 Textpixel in
derselben bestätigbaren Meldung und genau dieselbe Diagnosezeile.
Der instrumentierte Build setzt Koordinaten, Ausschnitt, Ausrichtung,
Farbe und Sprechmodus, speichert diese Register und lädt sie erneut.
Die Quellprüfung erklärt die unveränderte Ausgabe: Die Kanalroutinen
lesen diese Register beim normalen Debugtext bzw. v6-Dialog nicht
als Layoutoption. Das ist kein Beleg dafür, dass ein Szenentext
oder eine Figur dieselben Einstellungen ignoriert.

Der vorhandene normale Studio-Autorenweg bleibt
„Testmarke protokollieren“ bzw. „Bestätigung anzeigen“. Es
entsteht weder eine neue Bedieneinstellung noch eine Pflichtabnahme.

## Sprecherlose Raummeldungen und Einprägung von Bildtext

[Station-7-Gegenprobe in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49417497432/artifacts/16821426091):
Mit `printMumble`, mit `printOverhead` und ohne beide Zusätze waren
alle 1.796 veränderten Pixel der sprecherlosen Meldung an derselben
Stelle identisch. Die beiden Register ändern hier nichts Sichtbares;
das wird nicht auf Texte mit tatsächlichem Sprecher übertragen.

Im Bildtext setzt `cursorPrintOverhead` nach `cursorPrintMumble`
die Einprägung wieder auf den normalen Zustand zurück. Vor dem
Neuzeichnen waren in beiden Bereichen 400 und 840 Textpixel
sichtbar, danach 400 und 0, genau wie im unveränderten Kontrollfall.
Der [normale Editorweg](V6_RASTER_TEXT_LIFETIME_PLAN.md#nachweis-im-regulären-studio)
behält dafür die vorhandene Checkbox „Text im Raumbild behalten“.
Die drei Rohbefehl-Varianten sind eine Vergleichsprobe und kein
zweiter Bedienweg.
