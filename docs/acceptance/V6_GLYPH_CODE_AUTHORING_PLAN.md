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

## Nachweis im regulären Studio

[Die gemeinsame Chrome- und Stock-ScummVM-Prüfung](https://github.com/nauen/adventure_studio/actions/runs/48520055207/artifacts/16391733675) speichert
die drei Schritte normal im Interaktionseditor und öffnet das Projekt
bei 430 px wieder. Desktop und Mobil erzeugen identische ZIPs
(SHA-256 ee80f18431ef66f3928f3ab132dddf58e3ad0fda2855f86436ff835a61c7116e). Die fertige Beschriftung entspricht
zunächst AB14, dann AB aus der gewählten zweiten Tabellenzeile. Ein
ungültiger Code lässt AB unverändert. Auch das Ändern der Ursprungsliste
ändert die bestehende Kopie nicht; erneutes Übernehmen zeigt AB54.
Alle fünf Spielbild-Vergleiche messen dieselben Zeichenformen wie
bekannte Textwerte (Abweichungen 0, 0, 0, 0, 0 Pixel).
Beide bisherigen Endläufe und der unveränderte Kontrollspielstand bleiben.

Direkte Buchstabeneingabe für Zeichencode-Plätze und ein gesonderter
Projektzeichensatztest bleiben offen.
