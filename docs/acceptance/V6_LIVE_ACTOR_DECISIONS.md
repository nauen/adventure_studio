# Laufende Abläufe an der tatsächlichen Figurenbewegung ausrichten

Eine Abzweigung in einer Interaktion oder einem Hintergrundablauf kann nach
einem Wartepunkt die momentan laufende Bewegung oder die X-/Y-Position
einer im Projekt benannten Figur abfragen. Die Position gehört zum eigenen
Raum der Figur, nicht zum Bildschirm. Bewegung wird als 1 oder 0 gelesen;
es ist weder ein Zielpunkt noch eine vorab gespeicherte Spielvariable.
Ein geplanter Schritt soll erst nach dem tatsächlichen Lauf beginnen können,
ohne dafür eine globale Hilfsvariable regelmäßig nachzuführen.

## Nachweis: Hintergrundablauf in Station 7

Im normalen Ablaufeditor wurde der Wartungsroboter nach Namen ausgewählt.
Die gespeicherte Folge fragt Bewegung während der Fahrt, Stillstand nach
der Fahrt und die X-Position am Ziel ab. Bei 1440 und 430 Pixeln wieder
geöffnet; die normalen Spielarchive waren bytegleich (SHA-256:
`fced60275b10052a2f73798ba03e7cc06323a345228d5781f0a3b5ae5494eefd`).

Im unveränderten ScummVM erreicht die erste Fahrt alle drei Prüfschritte
und den gemeinsamen Folgeschritt (15). Erneutes Auslösen am Ziel lässt
nur den Bewegungszweig aus (14). Beide bisherigen Enden und der
Kontrollspielstand bleiben erhalten. [Studio- und Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/49733116194/artifacts/16969419354).

Y-Abfragen, die Auswahl im Interaktionsablauf und die Reihenfolge bei
Escape sind in gezielten Modell-/Exporttests geprüft. Der verlinkte
Spieltest belegt dagegen nur Bewegung und X im Hintergrundablauf.
2-V6 bleibt offen.
