# Eigene Startwerte für wiederverwendbare Hintergrundabläufe (SCUMM v6)

Ein Hintergrundablauf kann beim Start einen Spielwert speichern und auch nach einer Wartezeit damit rechnen. Wenn mehrere Interaktionen denselben Ablauf aufrufen, soll jede bei Bedarf einen anderen Startwert übergeben können, ohne einen gemeinsamen Spielwert umzuschreiben oder den Ablauf zu duplizieren.

- Im normalen Schritt **Hintergrundablauf starten** zeigt **Startwerte für diesen Aufruf** nur die vom gewählten Ablauf tatsächlich übernommenen Eingaben. Pro Eingabe wählbar: der bisherige Standardwert, eine feste ganze Zahl oder ein vorhandener Spielwert. Die Auswahl wird für diesen Schritt gespeichert und kann einzeln zurückgesetzt werden.
- Derselbe Ablauf wird mit nativen Aufrufargumenten gestartet. Standardstarts, automatische Raumauslöser und der aufgerufene Ablauf selbst behalten ihr bisheriges Verhalten. Ein anderer Aufrufwert schreibt nicht in die ursprüngliche Spielvariable.
- Die Grenzen stammen aus dem mitgelieferten Compiler: höchstens 16 verschiedene Eingaben ohne einen lokalen Wiederholungszähler, literale Zahlen als vorzeichenbehaftetes 16-Bit-Wort. Keine zusätzliche Anzahlgrenze im Formular.

## Abnahme vor Integration

Der Station-7-Export muss beim Öffnen, Ziehen und Schließen desselben Objekts denselben Hintergrundablauf mit 7, 24 und dem unveränderten Standard 41 starten. Der Start mit 24 muss den Startwert behalten, nachdem der Aufrufer den Quellspielwert auf 63 gesetzt hat; der bisherige Spielwert 41 muss in allen drei Fällen unverändert bleiben. Die Werte werden erst nach dem Warten im gestarteten Ablauf gemeldet. Beide bisherige Enden und der Kontrollspielstand bleiben erhalten. Desktop-Autorenschritte, 430-Pixel-Wiederöffnung und bytegleiche Spieldateien prüfen; den so erzeugten Export ohne Änderung in ScummVM spielen. Vor Bestehen kein formaler Phasenabschluss.

## Nachweis im regulären Studio

[Desktop-/Handy-Autorenschritte](https://github.com/nauen/adventure_studio/actions/runs/48567421493/artifacts/16415607419)
und [unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48568776818/artifacts/16415729039) sind über denselben bytegleichen Export verknüpft.
Öffnen übergibt die gespeicherte Zahl 7, Ziehen übernimmt den beim Aufruf aktuellen Wert 24
und Schließen behält den bisherigen Standard 41. Der gestartete Ablauf liest 24 auch
nachdem die Quelle 63 geworden ist. Die bisherige Eingabe bleibt in allen drei
Fällen 41. Beide Station-7-Enden und der Kontrollspielstand bleiben erhalten.
