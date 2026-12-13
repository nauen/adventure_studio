# Im Rätsel die aktive Zeile und Spalte einer Tabelle verwenden

**Teilfunktion für 2-V6; Browser- und Spielprüfung belegt.** Ein Schaltbrett,
Terminal oder eine Raummatrix soll mit derselben Interaktion die aktuell
ausgewählte Zelle lesen und ändern können. Das Studio kann bereits feste
Tabellenzellen und den zur Laufzeit gewählten Index einer Werteliste.
Diese Erweiterung ergänzt zwei unabhängig gewählte Tabellenachsen im normalen Studio.

## Kleinste vollständige Lösung

Bei einer Tabellenzelle im Spielwert-Werkzeug für Zeile und Spalte jeweils
eine feste Position oder einen vorhandenen Spielwert wählen. Dieselbe
Auswahl für Quelle, Ziel und Bedingung verwenden. Keine Auswahl mit
vorab ausgerechneten Kombinationen aller Spielwerte, keine Formeleingabe
und kein Expertenmodus. Bestehende feste Zellverweise und Listen bleiben
bytegleich. Eine Tabellenzeile und ihre Spalten werden für Autoren ab 1
nummeriert; der native Index beginnt bei 0.

Für einen ungültigen Index darf das Spiel weder eine Nachbarzelle ändern,
noch aus einer nicht vorhandenen Zelle lesen. Eine darauf bezogene
Bedingung ist auch bei „ungleich“ nicht erfüllt. In ScummC wertet der
binäre UND-Operator beide Operanden aus; daher die Zelloperation
mit einem echten bedingten Sprung schützen, wie bei der vorhandenen
[dynamischen Werteliste](V6_STATE_LIST_DYNAMIC_INDEX_PLAN.md). Die beiden
nativen Grenzen entsprechen den wirklichen Abmessungen, nicht der
Größe der Mini-Fixture.

## Abnahme

Ein Schaltbrett mit zwei Zeilen und drei Spalten im normalen Studio
einrichten. Dasselbe Bedienelement in den Spielzuständen (1,3) und (2,1)
benutzen; beide nacheinander prüfen. Spalte 0, Spalte 4, Zeile 0 und
Zeile 3 dürfen nichts schreiben oder eine Lesebedingung auslösen.
Eine feste und eine variable Achse müssen kombinierbar bleiben.
Desktop und 430 Pixel: speichern, erneut öffnen und bytegleich
exportieren. Im gleichen unveränderten ScummVM beide Zellwerte und
unveränderte Nachbarzellen nach einem echten Speichern/Laden sehen.
Beide vorhandenen Spielenden bleiben spielbar.

## Nachweis im regulären Studio

[Browser- und Spieltest mit Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/49060968980/artifacts/16653399302):
In Station 7 wählt dieselbe Rätselaktion die Zeile und Spalte aus
Spielwerten. Sie schreibt 513, liest die gewählte Zelle zurück und prüft
eine Bedingung darauf. Das Spiel erreicht die Erfolgsantwort sowohl bei
(1,3) als auch bei (2,1). Die vier unabhängig gewählten ungültigen
Koordinaten (0,1), (1,4), (3,1) und (1,0) lösen nur die Rückfallantwort
aus; die Prüfung aller sechs Zellen zeigt keine fremden Änderungen.
Nach einer absichtlichen Änderung stellt natives Laden den gespeicherten
Tabellenzustand wieder her. Beide bisherigen Enden und der Kontrollspielstand
bleiben unverändert.

Chrome speichert und öffnet das Projekt bei 1440 und 430 Pixel erneut.
Projektdateien und ZIP-Exporte sind bytegleich; die unveränderte
ScummVM-Instanz prüft den Originalexport. SHA-256 des ZIP:
`30668ee0733099f4abbd518dff17edfd08492ca0a694fb28037024cdde1b2cbe`.

Belegt ist die zweidimensionale Worttabelle, nicht jede ScummC-Variante
zur Allokation oder Freigabe. Die Pflichtabnahme 2-V6 bleibt offen.
