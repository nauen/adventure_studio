# Welche Texteinstellungen im v6-Ziel tatsächlich wirken

**Gezielte Quell- und Laufzeitprüfung, kein neuer Funktionszähler.**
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
