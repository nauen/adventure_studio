# SCUMM v6: Zeichen als Rätselzustand speichern

**Native Semantik nachgewiesen; der reguläre Autorenweg ist noch offen.** Die Autorenaufgabe ist ein änderbarer
Code oder kurzer Text im laufenden Spiel: Zeichen speichern, lesen und aus dem
aktuellen Spielstand wieder anzeigen. Zum Beispiel wächst ein Archivcode in
Professor durch zwei Interaktionen; die Reihen eines Codefelds ändern sich
unabhängig voneinander. Kein zweiter Skripteditor, keine Optionsliste nach
Opcode. Numerische Wertelisten und unveränderliche Textbausteine bleiben
unverändert.

## Was bereits da ist, was tatsächlich fehlt

- Das normale Studio hat benannte numerische Wertelisten; deren `StateList`
  akzeptiert nur vorzeichenbehaftete Wörter und initialisiert mit `dimInt`.
  Numerische Variablen in einer Raummeldung und gespeicherte Textbausteine
  sind eigene Funktionen, ersetzen aber keinen am Spielstand änderbaren
  Zeichenspeicher.
- Im festgeschriebenen [ScummC-Quellstand][scc] nehmen `dimChar` und
  `dimChar2` einen Array-Verweis und ein bzw. zwei Höchstindizes an.
  Der [Parser][parse] unterstützt `Liste[Zeile,Spalte]`.
- In [ScummVM 2.9.0][native] sind Zeichen-Speicher in klassischem v6
  Byte-Speicher; die numerischen DIM-Varianten fallen dort auf Wort-Speicher
  zurück. Getrennte UI-Modi für die Wort-Aliasse bringen keinen zusätzlichen
  Autorennutzen. ScummVM legt je Dimension Höchstindex plus eins an.
  Die Laufzeit prüft bei Zugriffen den linearen Gesamtindex, nicht beide
  Koordinaten einzeln: Das Studio darf eine ungültige Spalte nicht unbemerkt
  in die nächste Zeile überlaufen lassen.
- [Textauflösung][text] liest beim String-Platzhalter den Zeiger aus einer
  Variablen und interpretiert die Bytes bis zum ersten Terminator als
  SCUMM-Text, einschließlich Steuerzeichen. Eine zweidimensionale Matrix
  darf deshalb nicht stillschweigend wie eine Sammlung unabhängiger
  nullterminierter Strings ausgegeben werden.

## Kleine, trennscharfe Abnahme vorbereiten

1. **Native Vorprobe:** Im normalen Professor-Referenzweg ausschließlich
   ein separates Sichtfeld verwenden. Im Testexport die vom Studio schon
   bereitgestellten Rätselbedingungen für eine sichtbare Statusmeldung
   verwenden. Im selben Raum bei Hin- und Rückkehr zwei unterschiedliche
   sichtbare Ergebnisse auslösen, ohne Enden oder reguläre Bedienung zu
   ändern. Kernsequenz für gepinnte Toolchain und Stock-ScummVM:
   ```c
   dimChar(Code,3);
   Code[0] = 65;
   Code[1] = 66;
   Code[2] = 0;
   Code[3] = 67;
   dimChar2(Feld,1,2);
   Feld[0,2] = 88;
   Feld[1,0] = 89;
   Feld[1,2] = 90;
   ```
   `Code` und `Feld` als globale `int*` deklarieren. Vor Ausgabe das
   genaue Byte-Tupel `[65,66,0,67]` separat prüfen; sichtbare Ausgabe
   muss beim Terminator enden (AB, nicht ABC). Für die Matrix sind 88,
   89 und 90 an den drei Koordinaten getrennt zu beobachten. Anschließend
   vor dem Ändern speichern, Zielzeichen und zweite Zeile ändern, laden
   und die ursprünglichen Bytes und sichtbare Ausgabe erneut prüfen.
   [Testdaten für alle drei Phasen](../../tests/fixtures/character_storage_witness.json)
   sind vorbereitet. Für die Textanzeige den bereits vorhandenen nativen
   Weg „Spielaktion mit einem Textwert beschriften“ (`setVerbNameString`)
   als Beobachter statt einer neuen Textausgabe verwenden.
   Ein Test mit Obergrenzen und Werteverteilung ist ausreichend; keine
   drei separaten Vollspieltests. Vorprobe allein schließt keine Zeile.
2. **Autorenweg:** Vorhandene Wertelisten am normalen Spielzustandswerkzeug
   um einen passenden Zeichen-/Code-Typ ergänzen; Zeilen/Spalten nur anbieten,
   wenn es für den Datentyp nötig ist. Lesende Vergleichsaktionen und eine
   verständliche Änderungsaktion wiederverwenden. Vorhandenen Projektzeichensatz
   nutzen. Null als Terminator semantisch vom sichtbaren Zeichen »0«
   unterscheiden; reservierte Formatbytes nicht als frei formatierten Autorentext
   ausgeben. Byte- und sichtbare Textgrenzen aus der tatsächlich gewählten
   Laufzeit und Ausgabe herleiten; keine Demo-Grenze erfinden.
3. **Zielprüfung:** Im regulären Editor beide Formen anlegen und verändern,
   speichern, am Desktop und bei 430 px wieder öffnen und den identischen
   DOS-Export im unveränderten ScummVM prüfen. Für dynamische Auswahl vor
   dem nativen Lesen/Schreiben jeweils Zeile und Spalte getrennt prüfen,
   einschließlich letzter gültiger Spalte und erster ungültiger Spalte
   vor einer gültigen Folgereihe. Bestehende numerische Projektdaten und
   Professor-Enden erhalten. Erst danach konkrete Nachweise als Teilbeleg für
   `dimChar` und `dimChar2` in den Abgleich eintragen. Kompatible
   Zeichensatzgrenzen oder weitere Ausgabevarianten getrennt ausweisen.

[scc]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L793-L840
[parse]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1400-L1427
[native]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2964-L3024
[text]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1734-L1790

## Nachgewiesene Stock-Semantik

[Die gezielte ScummVM-Vorprobe](https://github.com/nauen/adventure_studio/actions/runs/48508678190/artifacts/16384008713)
kompiliert ein reines Forschungsprojekt mit einem bestehenden Station-7-Aktionsfeld.
ScummVM prüft alle sieben Feldzugriffe vor und nach der Änderung und nach
dem Laden des echten temporären Spielstands. Die angezeigte Beschriftung
wechselt AB → A4 → AB; das C hinter dem Nullbyte wird nicht angezeigt.
Der Ausschnitt der Verbbeschriftung ist nach dem Laden pixelgleich mit
dem ersten Bild. Die geänderte zweite Zeile wird getrennt zurückgesetzt;
die anderen zwei Matrixpositionen bleiben unverändert.

Der Test ersetzt einzelne Exportbefehle nur im Diagnosezweig. Er weist
keinen neuen Studio-Datentyp oder eine neue Bedienoberfläche nach;
für den Abgleich fehlt weiterhin der reguläre Autorenweg.
