# Gespeicherte Zeichencodes als Textwert übernehmen

Im normalen Interaktionseditor übernimmt „Textwert aus Zeichencodes
übernehmen“ eine Liste im Zeichencode-Format oder eine einzelne
Tabellenzeile. Danach steht die Kopie als gewöhnlicher Textwert zur
Verfügung, etwa für „Spielaktion mit einem Textwert beschriften“.
Die Gruppe bleibt unter den bestehenden Textaktionen.

Der erste leere Codeplatz (Byte 0, nicht das sichtbare Zeichen „0“)
beendet die Kopie. Ist die Quelle vollständig befüllt, bekommt die Kopie
ihren eigenen Abschluss. Eine ungültige Textsteuerung oder eine
Überschreitung der 269-Byte-Grenze dieser Ausgabe lässt den bisherigen
Textwert unverändert. Der ursprüngliche Spielwert bleibt in allen Fällen
erhalten. Die Funktion begrenzt nur die Anzeige, nicht die Länge der
gesamten Rätselliste. Eine Tabellenzeile wird getrennt von Nachbarzeilen
ausgelesen.

Die [Stock-Vorprobe](https://github.com/nauen/adventure_studio/actions/runs/48517956273/artifacts/16391616931)
bestätigt die native Semantik: AB14 aus einer voll befüllten Liste,
AB mit einem Nullbyte in der Mitte, und zwei ausdrückliche Fehlerfälle
bei einem Steuerbyte oder zu langem Eingabetext. Der Quellversuch allein
ist keine reguläre Studio-Abnahme.

Der reguläre Test vergleicht dieselben gewöhnlich gespeicherten
Bezeichnungen im Spielbild mit drei bekannten Texten. Er prüft die
unabhängige Tabellenzeile, gespeicherte Kopien bei ungültigen oder
später geänderten Listen und erneutes Übernehmen des geänderten Codes.
Direkte Buchstabeneingabe für Zeichencode-Plätze und ein gesonderter
Projektzeichensatztest bleiben offen.
