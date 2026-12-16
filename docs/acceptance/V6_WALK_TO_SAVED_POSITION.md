# Station 7: Sichtbar zu einem gemerkten Ort zurücklaufen

**Phase 2, Teilabnahme im regulären Studio und in unverändertem ScummVM belegt.** Eine Figur soll nach einem Alarm zum Punkt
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

[Chrome- und ScummVM-Berichte für denselben Export](https://github.com/nauen/adventure_studio/actions/runs/48168838469/artifacts/16221839240): Bei
430 px frisch geöffnet, exakt zwei neue Schritte. Normal lief der Roboter
von (220, 116) über X233,75 nach (288, 135). Nach Escape lief er von
(100, 96) über X114,75 bis (220, 116). Mit negativem X blieb die
Position unverändert. Beide früheren Endläufe und der Kontrollspielstand
bestanden. Die Laufzeitprobe belegt keine beliebigen Hindernisse oder
verschachtelten Listen zur Laufzeit.
