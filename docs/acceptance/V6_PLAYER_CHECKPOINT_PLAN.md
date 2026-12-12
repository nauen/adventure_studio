# Nach dem Laden die gespeicherte Spielfigur weiterspielen

**Teilnachweis für 2-V6, Prüfung offen.** Eine Geschichte mit mehreren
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
Figur. Das Zwischenstand darf sich beim Laden nicht ändern.

Dasselbe gespeicherte Studio-Projekt bei 1440 und 430 Pixeln öffnen und
bytegleich exportieren. Den Export in unverändertem ScummVM prüfen,
einschließlich beider bisheriger Enden und des Kontrollspielstands.
Keine zusätzliche Speicheroberfläche, kein Modus für Experten.
