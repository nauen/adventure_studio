# Station 7: Ein Rätsel reagiert auf ein bewegtes Raumobjekt

Im regulären Interaktionseditor **Abstand: Alarm ausloesen
(Raumobjekt: AlarmPanel)** und als Ziel **Raumpunkt** wählen. Die
Bedingung nutzt die aktuelle Objektposition ohne Hilfsfigur.

Im [Browser](https://github.com/nauen/adventure_studio/actions/runs/47731163115/artifacts/16021986511) entstehen beide
Varianten für Punkt (104, 40): `<= 48` und `> 48`. X=320 wird
zuerst abgewiesen. Beide Varianten werden gespeichert, mobil und am
Desktop erneut geöffnet und aus dem normalen Studio exportiert.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47731749693/artifacts/16022607155) bestätigt
fern → nah → fern, während die gemessene Mitte des Alarmpanels
bei X 47,75 → 87,75 → 47,75 liegt. Beide ursprünglichen Endläufe
und der Kontrollspielstand bleiben erhalten. Die beiden vom Browser
exportierten Spieldateien sind bytegleich mit den getesteten Dateien.
ZIP SHA-256:
`7df4779fd4a17337ebb4a5d922fdf7477a86014ceb3c179e118503b64e5c30e5`.

Teilnachweis für `getDistObjPt`. Zwei Raumobjekte, ein aufgenommenes
Objekt als Bezug und der separate Punkt-Punkt-Befehl sind hier nicht
nachgewiesen.
