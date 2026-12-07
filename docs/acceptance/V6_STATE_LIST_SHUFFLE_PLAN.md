# Rätselvarianten: einen Teil einer Werteliste mischen

Im normalen Interaktionseditor am Professor-Foto „Werteliste mischen“
wählen. Die ausgewählte Liste setzt zunächst den ganzen Bereich.
Für das Rätsel sollen nur die Plätze 2 bis 4 neu sortiert werden.
Plätze 1 und 5 markieren die unveränderten Ränder. Ein Bildhinweis
unterscheidet sechs gültige Reihenfolgen mit denselben drei Werten;
fehlt ein Wert, ist er doppelt oder ändert sich ein Rand, zeigt die
Aktion keinen dieser Hinweise.

[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L918-L923)
übergibt eine Liste und zwei Indizes an das v6-Opcode.
[Unverändertes ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3327-L3349)
vertauscht Werte innerhalb des Bereichs, einschließlich beider Grenzen.
Es garantiert keine andere Reihenfolge bei jedem Aufruf und keine
Gleichverteilung. Der Editor prüft die Grenzen vor dem Export. Bei
Escape wird eine noch nicht ausgeführte Mischung nachgeholt, eine
bereits ausgeführte Mischung nicht wiederholt.

**Prüfplan.** Normal anlegen, Bereich eingrenzen, speichern, mobil
wieder öffnen, denselben Download in unverändertem ScummVM spielen.
Mehrere Mischversuche sind zulässig; eine gültige veränderte Reihenfolge
muss sichtbar werden und nach Speichern/Laden erhalten bleiben. Beide
ursprünglichen Enden bleiben Regression. Escape-Reihenfolge ist im
Quelltest getrennt geprüft; ein sichtbarer nativer Escape-Witness steht aus.
