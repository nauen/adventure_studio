# Mehrere aktuelle Werte in einer Statusmeldung

**2-V6, in Arbeit.** Autoren sollen den Zustand eines Rätsels in einer
einzigen Meldung zusammenfassen können, zum Beispiel „Druck: 37 bar,
Ladung: 84 %, Anlage bereit“. Die Reihenfolge der Text- und Wertebausteine
ist Teil der Meldung. Die Werte werden beim Anzeigen gelesen, nicht beim
Speichern oder Export festgeschrieben. Bestehende Meldungen bleiben
unverändert.

- Im vorhandenen Meldungseditor Text schreiben und weitere Textstücke,
  Zahlenwerte oder benannte Textwerte hinzufügen, ordnen und entfernen.
  Werte auswählen, keine Platzhalter eingeben. Den vollständigen Textfluss
  vor dem Speichern sichtbar machen. Es braucht keinen zweiten Editor.
- Native Ersetzungen nach dem gepinnten
  [ScummC-Stringlexer](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_lexer.c#L90-L155)
  und dem
  [v6-Zeichenkettenwandler](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1462-L1486)
  für Zahlen und gespeicherte Texte. Vom Autor eingegebene Prozentzeichen
  bleiben Text. Objekt- und Aktionsnamen aus ihrem jeweiligen nativen
  Kanal sind eigenständige Folgefälle, keine Voraussetzung für diese Meldung.
- Die klassische Meldung reserviert 512 Ausgabebytes einschließlich NUL.
  Für den längstmöglichen Wert Platz lassen, nicht mitten in der Meldung
  kürzen. Zahlen können bis zu elf Zeichen belegen. Bei Textwerten zählt
  der bekannte Höchstwert des bestehenden Textwert-Typs; eine genauere
  Grenze kann später aus allen möglichen Zuweisungen abgeleitet werden.

## Abnahme

In Station 7 eine einzige Meldung normal authorieren, mit Druck, Ladung
und wechselndem Textwert. Zwei Schalter ändern die Werte: 37 / 84 / „Ready“
und −2 / 9 / „Check“. Jede Live-Ausgabe muss in unverändertem ScummVM am
selben Ort pixelgleich zu einer getrennten statischen Vergleichsmeldung
sein. Prozentzeichen bleiben erhalten. Am Desktop und bei 430 px wieder
öffnen, bytegleich exportieren und beide alten Enden samt Kontrollspielstand
prüfen. Ein vorbereiteter Modell- oder Spieltest ersetzt den Editorbeleg
nicht.
