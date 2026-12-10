# Buchstabencodes ohne Zeichentabelle eingeben und ausgeben

**Vorbereitung.** Der technische Speichertyp für 0–255 funktioniert in
Rätselwertelisten und -tabellen (#847). Für eine Autorenaufgabe wie
„Ein Hinweis ändert den Archivcode MÜ17 zu MÜ47“ reicht die Einstellung
noch nicht: Der Autor soll normale Buchstaben eingeben und den
Spielstandscode als lesbaren Hinweis nutzen können, nicht Zahlen
in einer Zeichentabelle nachschlagen.

## Kleinster gewöhnlicher Ablauf

1. Im vorhandenen Rätselwert-Werkzeug für einen Zeichenplatz das gewählte
   Projektzeichen direkt eingeben oder aus demselben Projektzeichensatz
   wählen. Bei mehreren Zeichen dieselbe Liste verwenden. Der
   Zeichencode-Modus und bereits gespeicherte numerische Startwerte
   bleiben weiter zugänglich; ein vorhandener Wert darf beim Öffnen
   nicht zu einem anderen Zeichen umgedeutet werden.
2. Zeichen einer Liste im bestehenden Textwerkzeug als Code einsetzen.
   Die Ausgabe verwendet nur den ersten nullterminierten Abschnitt
   der Liste. Für ein Raster zunächst eine einzelne Zeile bewusst
   auswählen, nie die ganze Matrix stillschweigend wie Text lesen.
   Kein zweiter Skripteditor, keine Spezialausgabe für jedes Element.
3. Das Studio exportiert Schriftzeichen über denselben Projektcodec wie
   bereits vorhandene Raummeldungen und gespeicherte Texte. Eingaben aus
   anderen Sprachen bleiben vollständig erhalten, sofern der aktuelle
   Projektzeichensatz sie wirklich kennt; andernfalls zeigt das Studio
   einen überprüfbaren Fehler, keinen stillen Ersatzbuchstaben.

## Einbindung in den vorhandenen Export

Der Compiler erzeugt den Sprach-/Textzeichensatz erst aus der tatsächlich
verwendeten Zeichenmenge. In `scumm_toolchain.py` werden Listen und Raster
derzeit zu Beginn der Bootstrap-Erzeugung eingefügt, vor `_voice_charset`.
Eine neue Unicode-Eingabe muss daher als Zeichen im Projekt gespeichert
bleiben und in die verwendete Zeichenmenge einfliessen. Erst nachdem der
Projektzeichensatz feststeht, werden die Anfangswerte und Schreibaktionen
zu nativen Bytewerten aufgelöst. Sonst kann ein nachträglich ergänzter
Buchstabe die Zuordnung eines schon gespeicherten Werts ändern. Bereits
bestehende numerische Byte-Werte nie ungefragt ummappen.

Ein Test mit zwei Zeichensätzen (ASCII und gezieltem bereits unterstütztem
deutschen Glyphenpaket) muss zeigen, dass altes Zahlenmaterial unverändert
bleibt und ein neu gespeichertes Zeichen nach Export tatsächlich aus der
für dieses Spiel erzeugten oder bestätigten Zeichenzuordnung kommt.

## Sichere native Ausgabe ohne neue künstliche Grenze

- In [der nativen Vorprobe][stock] trennt das erste Nullbyte den Text.
  0 ist nicht das sichtbare Zeichen „0“. Der Rest der Liste kann
  weiterhin für unabhängige Zahlenzustände relevant sein.
- Rohe Byte-Listen bleiben voll nutzbar. Vor einer Textausgabe ein
  begrenztes, eigenständig nullterminiertes Abbild des betreffenden
  Ausschnitts erzeugen. Das verhindert, dass eine volle Liste ohne
  Terminator über ihre Grenzen gelesen wird. Eine Stelle, die während
  des Spiels aus einer Zahl befüllt wurde, kann ein Steuerbyte wie 255
  enthalten; nicht als direkt eingebetteten Text interpretieren.
- Beim normalen Text gelten die tatsächlich verwendeten Puffergrenzen
  der Zielausgabe, nicht willkürlich die Größe eines Demos. Für
  Spielaktionsbeschriftungen teilt sich der vorhandene normale Pfad die
  dokumentierte native 269-Byte-Ausgabegrenze (einschließlich separatem
  Terminator im Laufzeitpuffer). Für Fehler zur Laufzeit braucht der
  Autor eine eindeutige Option zur Behandlung statt heimlicher
  Kürzung. Andere Ausgabekanäle haben andere reale Grenzen.
- Prüfen, ob ein reines, auf dem bereits bestehenden Code basierendes
  Anzeige-Vorschaubild vor dem Export sinnvoller als ein völlig neues
  Editorfeld ist. Keine neue Schriftverwaltung für diese Aufgabe.

## Scharfe Testfälle, bevor der Editor erweitert wird

- Normalen Projektzeichensatz und einen vom Projekt unterstützten
  Nicht-ASCII-Buchstaben nutzen. Durch zwei gewöhnliche Aktionen ergibt
  das gleiche Archivfeld AB → A4 → AB; nach Laden bleibt der native
  Spielstand maßgebend. Zusätzlich den Buchstaben vor und nach
  Browser-Wiederöffnung bei 430 px verifizieren, Exporte bytegleich.
- Den Code mit echtem NUL in der Mitte ausgeben; C nach dem Terminator
  bleibt im Rätselzustand lesbar, ist aber nicht Teil der Beschriftung.
- Die letzte zulässige Position der Zeile ohne Nullbyte befüllen.
  Ausgabekopie garantiert trotzdem Ende; eine mitlaufende Nachbarzeile
  darf niemals erscheinen. Nie ungeprüft über 269 Bytes in den
  Spielaktions-Renderer, keine stillschweigende Kürzung.
- Ein Steuerbyte aus gewöhnlicher Spielwert-Aktion schreiben und
  nachweisen, dass die ausdrücklich gewählte Fehlerbehandlung statt des
  Steuerbefehls anspringt. Numerische Werte und Referenzspiel-Enden
  bleiben unverändert. Kein versteckter Eingriff in Spielstände.

[stock]: https://github.com/nauen/adventure_studio/actions/runs/48508678190/artifacts/16384008713

## Nachgewiesene Stock-Vorprobe zur Ausgabe

[Die gezielte Stock-Sonde](https://github.com/nauen/adventure_studio/actions/runs/48517956273/artifacts/16391616931)
kopiert einen dynamischen Code in eine separat nullterminierte Anzeige:
Die komplett befüllte Liste wird als AB14 sichtbar. Null in der Mitte
begrenzt die zweite Ausgabe auf AB; C bleibt in der Liste. Ein Steuerbyte
und ein zu langer Code (270 Zeichen für die 269-Byte-Ausgabe) führen zur
identischen, ausdrücklich gewählten Fehleranzeige INVALID, nicht zu
Kürzung oder Interpretation des Steuerbytes. Alle vier erwarteten
Zeichenfolgen sind nativ protokolliert und als Spielbilder erhalten.
Dieser Lauf ändert nur den Diagnose-Quelltext; ein normaler
Autorenablauf und ein gesonderter Projektzeichensatztest fehlen noch.

Für die erste reguläre Ausgabe kann die bestehende Textwert-Funktion
eine Zeichenwerteliste oder eine einzelne Tabellenzeile übernehmen.
Vor der Kopie wird der gesamte zur Ausgabe gehörende Abschnitt geprüft.
Bei ungültigem Inhalt bleibt der vorige Textwert unverändert; erlaubt
ein späterer Autorenpfad eine Entscheidung anhand des Ergebnisses,
soll das als gewöhnlicher Spielwert sichtbar sein. Erfolgreich geprüfte
Zeichen werden in einen unabhängigen Textwert kopiert, nicht als
Zeiger auf eine veränderbare Rätselliste weitergereicht.
