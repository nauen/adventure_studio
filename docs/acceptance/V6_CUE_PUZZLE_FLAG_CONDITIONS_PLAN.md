# Eine Spielmarke in einem Hintergrundablauf abfragen

Belegter Teil von 2-V6, keine vollständige Pflichtabnahme. Ein
Hintergrundablauf kann eine benannte Spielmarke prüfen, ohne dafür
einen Zahlenwert zu spiegeln. In Station 7 wählt die laufende
Druckprüfung abhängig von „Siegel geprüft“ einen anderen Zweig.

Im vorhandenen „Wenn …, sonst …“ bzw. „Ablauf nur fortsetzen, wenn“ die
Spielmarke mit „gesetzt“ oder „nicht gesetzt“ wählen. Es gibt keine Zahl
oder zweite Vergleichsgröße für Spielmarken. Beim Wechsel der Bedingung
bleiben die vorhandenen Zweige unverändert. Normale Vergleiche und
temporäre Werte bleiben erhalten. Nicht „Fälle“ um einen numerischen
Spielmarkenmodus erweitern.

## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49111128793/job/151070914942):
Im vorhandenen Ablaufeditor eine Ja/Nein-Bedingung mit zwei Zweigen
einrichten. Eine zweite, nicht gesetzte Marke als Fortsetzen-Bedingung
vor den gemeinsamen Folgeschritt verschieben und erneut auswählen.
Das Projekt regulär speichern, bei 430 px wieder öffnen und exportieren.
Das [belegte ZIP](https://github.com/nauen/adventure_studio/actions/runs/49111128793/artifacts/16675577146)
ist am Desktop und Handy bytegleich:
`dd1326ddf372db52bf3063bd6d6bdc1f9aacaeb055fc374c22a4805bfb9b0f10`.

Stock ScummVM nimmt bei gesetztem und bei zurückgesetztem Siegel
unterschiedliche Zweige und erreicht danach denselben Folgeschritt.
Wird der Ablauf vorher gestoppt, bleibt der Folgeschritt aus. Beide
bisherigen Enden und der Kontrollspielstand bleiben erhalten. Die
zweite Marke wurde im Spiel als erfüllte Fortsetzen-Bedingung geprüft;
eine gesetzte Sperrmarke als eigener negativer Lauf und weitere
automatische Auslöser sind in diesem Test nicht separat nachgewiesen.
