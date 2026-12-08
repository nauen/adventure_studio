# Station 7: Eine Figur an eine gemerkte Position zurücksetzen

**Phase 2, Teilabnahme im regulären Studio und in unverändertem ScummVM belegt.** Eine Figur soll nach einer
Einspielung an einen zuvor gespeicherten Punkt zurückkehren, nicht an
eine fest eingetragene Koordinate. Die X- und Y-Werte können aus einer
Messung, einer Variable oder einer Werteliste stammen. Die Figur wird
direkt an diesen Punkt gesetzt, nicht durch eine neue Wegsuche dorthin
geführt. Ungültige Werte ändern die Position nicht.

- „Figur an gespeicherte Position setzen“ im normalen Interaktionseditor
  wählen, Figur und zwei Werte auswählen. Speichern, bei 430 px frisch
  öffnen und das gleiche Spiel exportieren.
- In unverändertem ScummVM einen ersten Punkt vor dem Versetzen speichern
  und normal wiederherstellen. Einen ungültigen negativen X-Wert ablehnen.
  Einen anderen Punkt speichern, die Figur erneut bewegen und den zweiten
  Punkt beim Überspringen mit Escape wiederherstellen.
- Der native [Figurenversatz](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h)
  benutzt das bestehende `putActorAt`. Bei dynamischen Wertelisten
  prüft der Export den Platz vor dem Lesen; danach gelten die tatsächlichen
  Raumgrenzen. Nicht im Raum befindliche Figuren werden nicht teleportiert.
  Beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.

[Chrome- und ScummVM-Berichte mit demselben Export](https://github.com/nauen/adventure_studio/actions/runs/48157760147/artifacts/16213179172):
Der gespeicherte Standsunterschied ist genau eine neue Aktion. Der erste
Punkt (288, 135) war nach 4,027 s erreicht. Ein X-Wert von −1 ließ
die Figur bei (220, 116). Mit dem zweiten gemerkten Punkt (220, 116)
stellte Escape die neue Position schon nach 0,631 s wieder her.
Beide bisherigen Endläufe und der Kontrollspielstand blieben unverändert.
Dynamische Wertelisten sind gezielt im Exporttest geprüft, nicht in diesem Spiellauf.
