# Rätselgegenstände im normalen Editor auswählen

**Abgenommen.** Im Tab „Rätsel“ den Gegenstand zum Benutzen
und zusätzliche, nur mitzuführende Gegenstände per Namen auswählen.
Raumnamen helfen bei der Zuordnung, und Dekorationen sind keine
Inventaroptionen. Ein Wechsel des Benutzungsgegenstands ändert nicht
die übrige Auswahl, außer ein Gegenstand ist nun der Schlüssel und
kann nicht gleichzeitig als zusätzliche Voraussetzung ausgewählt sein.
Die gespeicherte Reihenfolge, die vorhandene Story-Datei und die
native Exportlogik bleiben erhalten.

**Abnahme:** Den bisherigen Schlüssel im kleinen regulären Studio-
Projekt durch ein Siegel ersetzen. Den Schlüssel und weitere Siegel
mitführen lassen. Desktop: prüfen, übernehmen und speichern. Handy:
neu öffnen, Schlüssel und Auswahl prüfen und bytegleichen Export
erzeugen. Dieselbe Datei in unverändertem ScummVM spielen. Mit der
neuen Benutzungsaktion öffnet sich die Tür erst, sobald auch das letzte
Siegel im Inventar liegt. Der alte Schlüssel öffnet sie auch mit vollständigem Inventar nicht.
Die gespeicherte Regel und die
exportierte native Regel sollen denselben Benutzungsgegenstand haben.

## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48967869717/artifacts/16613808506):
Kombiniertes Projekt am Desktop gespeichert und bei 430 px neu geöffnet.
Die nativen Downloads sind bytegleich. Ohne das letzte Siegel blieb die
Tür beim Benutzen von Siegel 1 zu. Mit vollständigem Inventar blieb sie
beim alten Schlüssel ebenfalls zu, öffnete sich mit Siegel 1 und der
Keller war erreichbar.
