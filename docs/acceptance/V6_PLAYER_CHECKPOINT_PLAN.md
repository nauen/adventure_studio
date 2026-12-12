# Nach dem Laden die gespeicherte Spielfigur weiterspielen

**Teilnachweis für 2-V6, bestanden.** Eine Geschichte mit mehreren
steuerbaren Figuren soll am gespeicherten Zustand fortsetzen, auch
wenn seit dem Sichern wieder eine andere Figur gesteuert wurde.

Kleinster vollständiger Nachweis in Station 7: Im normalen Studio die
zwei Wechselaktionen zum Status- und Fensterpult einrichten. Die
ursprüngliche Figur nimmt das Relais auf. Danach zur Pilotin wechseln,
einen eigenen Zwischenstand in der Luftschleuse sichern und weggehen.
Erst zur ursprünglichen Figur zurückwechseln, dann den Zwischenstand
laden. Die Pilotin muss an ihrer gesicherten Position und mit ihrem
eigenen Inventar erscheinen und sich durch normale Laufklicks steuern
lassen. Nach Rückwechsel bleibt das Relais bei der ursprünglichen
Figur. Der Zwischenstand darf sich beim Laden nicht ändern.

Dasselbe gespeicherte Studio-Projekt bei 1440 und 430 Pixeln öffnen und
bytegleich exportieren. Den Export in unverändertem ScummVM prüfen,
einschließlich beider bisheriger Enden und des Kontrollspielstands.
Keine zusätzliche Speicheroberfläche, kein Modus für Experten.

## Nachweis im regulären Studio

[Browser-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/49033189697/job/150821790433)
und [unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49036327501/artifacts/16643388667). Das
gespeicherte Projekt und die verlinkten ZIP-Exporte für 1440 und 430 Pixel
sind jeweils bytegleich. ZIP-SHA256:
`c9ae76a09e72b5646a4412444e5648090c83aa7462f03f148bd840ddc99528a6`.

Beim Laden erschienen die Pilotin und ihr eigenes Inventar wieder in der
Luftschleuse am gespeicherten Bildpunkt (42,25 / 34,75). Ein neuer Laufklick
bewegte dieselbe Figur zum Bildpunkt (153,25 / 105,75). Nach dem Rückwechsel
hatte die erste Figur ihr Relais. Der geladene Spielstand blieb bytegleich;
beide bisherigen Enden und der Kontrollspielstand bestanden ebenfalls.
Keine vollständige Pflichtabnahme von 2-V6.
