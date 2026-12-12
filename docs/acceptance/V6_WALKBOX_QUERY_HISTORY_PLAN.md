# Laufbereich-Abfragen beim Rückgängig/Wiederholen erhalten

**Umgesetzt und geprüft (2-V6, bestehende Projekte schützen).** Wer eine frühere
Laufzone entfernt, behält die Verweise auf die übrigen tatsächlichen
Polygone. Beim Rückgängigmachen müssen auch die expliziten Abfragen in
normalen Interaktionen zum ursprünglichen Polygon zurückkehren. Die
alte Studio-Undo-Funktion stellte die Geometrie wieder her, ließ aber
den zwischenzeitlich verringerten Abfrageindex stehen. Die sichtbare
Aktion konnte dadurch ohne Warnung eine andere Laufzone prüfen.

Der Verlauf berücksichtigt jetzt nur die expliziten Abfragen dieses
Raums. Unabhängig bearbeitete Texte bleiben erhalten. Wurde eine
betroffene Abfrage selbst inzwischen umgestellt, darf Undo nicht
darüber hinwegschreiben. Die Suche nach einem Laufbereich ohne feste
Auswahl wird nicht umnummeriert. Keine Änderung des Projektformats.

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM][artifact] prüfen in Station 7
den Index 3 → 2 → 3 → 2 → 3 für dasselbe Polygon. Nach dem letzten
Undo entspricht das gespeicherte Projekt bytegenau dem Ausgangsstand.
Am Desktop und nach Wiederöffnen bei 430 px entsteht dasselbe Spiel-ZIP:
`8913c11f39039ba4bbea182130505b2928352e32529bd60aac9df61d600fe0e3`.

Im unveränderten ScummVM wechselt die sichtbare Abfrage von 0 vor
dem Prüfklick auf 1 für den Punkt im wiederhergestellten Ostbereich.
Beide bisherigen Spielenden und der Kontrollspielstand bleiben
erhalten. Ein getrennt veränderter Hinweistext bleibt beim Undo
erhalten; eine in der Zwischenzeit ausdrücklich anders zugeordnete
Abfrage wird gegen versehentliches Überschreiben geschützt.

[artifact]: https://github.com/nauen/adventure_studio/actions/runs/49018238030/artifacts/16636141072
