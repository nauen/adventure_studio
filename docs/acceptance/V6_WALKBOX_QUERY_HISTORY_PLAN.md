# Laufbereich-Abfragen beim Rückgängig/Wiederholen erhalten

**Vorbereitung (2-V6, bestehende Projekte schützen).** Wer eine frühere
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

**Kleine Abnahme:** Station 7 mit einer normalen Punktabfrage für
den dritten Laufbereich öffnen. Den zweiten Bereich entfernen,
rückgängig machen und wiederholen. Die Abfrage hat dabei die Nummer
3 → 2 → 3 → 2, prüft aber stets dasselbe Polygon. Nach erneutem Undo
normal speichern, bei 430 px öffnen und bytegleich exportieren.
Unverändertes ScummVM zeigt die richtige Antwort für denselben Punkt;
beide alten Enden und der Kontrollspielstand bleiben erhalten.
