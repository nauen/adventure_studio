# Station 7: Sichtbar zu einem gemerkten Ort zurücklaufen

**Phase 2, Abnahme offen.** Eine Figur soll nach einem Alarm zum Punkt
zurücklaufen, den das Spiel zuvor gemessen hat, statt sofort dort zu erscheinen.
Der normale Interaktionseditor bietet „Figur zu gespeicherter Position laufen
lassen“. X und Y sind dieselben Spielwerte wie beim unmittelbaren Versetzen.
Der Befehl startet den nativen Weg; „Auf Actor warten“ bestimmt unabhängig,
ob der nächste Schritt auf die Ankunft wartet. Raumgrenzen und sichere
Listenindizes gelten wie beim Versetzen; der native Weg bleibt an die
Laufbereiche gebunden.

Der Chrome-Test ergänzt den Lauf und den separaten Wartepunkt in Station 7,
öffnet frisch mit 430 px und exportiert. In unverändertem ScummVM muss der
Roboter bei zwei unterschiedlichen gemerkten Zielen deutlich zwischen dem
Start- und dem Zielpunkt sichtbar sein. Ein Versuch mit negativem X darf
keinen Weg starten. Wird der Ablauf vor dem Laufbeginn mit Escape übersprungen,
muss der verbliebene Lauf mit anschließendem Warten ausgeführt werden; ein
direkter Versatz würde die Zwischenpositionsprüfung nicht bestehen. Beide
bisherigen Endläufe und der Kontrollspielstand bleiben Pflicht.
