# Mehrere aktuelle Werte in einer Statusmeldung

**2-V6, Teilnachweis.** Autoren können den Zustand eines Rätsels in einer
einzigen Meldung zusammenfassen, zum Beispiel „Druck: 37 bar,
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

## Nachweis im normalen Studio

In Station 7 wurde eine Meldung mit sechs Text- und Wertebausteinen
erstellt, gespeichert und frisch am Desktop und bei 430 px geöffnet.
[GitHub Actions](https://github.com/nauen/adventure_studio/actions/runs/49177415343/artifacts/16702894495) vergleicht denselben bytegleichen Export
(SHA-256 `0d1e4a00cb09f82f7a323ff53a1a0fe65aee78ecba060c7fe52fbb437fa35ff2`)
im unveränderten ScummVM. Die Varianten 37 / 84 / „Ready“ und
−2 / 9 / „Check“ sind pixelgleich zu ihren getrennten statischen
Vergleichsmeldungen am gleichen Ort. Prozentzeichen bleiben erhalten.
Beide alten Station-7-Enden und der Kontrollspielstand blieben erhalten.


## Deutsche Sonderzeichen

Ein Folgefehler im Export ließ zusammengesetzte Textteile und benannte Texte
bei der Zeichensatzplanung aus. Die Korrektur sammelt die tatsächlich
sichtbaren Zeichen auch aus diesen Quellen. Der [erneute Browser- und
Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/49180839707/artifacts/16704512294) prüft „Höhe“ in einem Textbaustein und „Prüfen“ als
laufenden Textwert. Desktop und Handy erzeugen bytegleich denselben Export;
beide Meldungen stimmen in unverändertem ScummVM pixelgleich mit den
statischen Vergleichstexten überein. Beide Enden und der Kontrollspielstand
blieben erhalten.
