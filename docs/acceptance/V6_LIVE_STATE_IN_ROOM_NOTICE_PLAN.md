# Einen veränderlichen Spielwert in einer Raummeldung anzeigen

Eine Raumaktion soll den aktuellen Wert aus dem Spiel anzeigen, statt für
jede mögliche Zahl eine eigene Meldung anzulegen. Zum Beispiel
„Reaktordruck: 37 bar“: Auswahl des Spielwerts im vorhandenen Meldungseditor
und normaler Text davor und danach. Keine Typografiearbeit und kein freies
Skript- oder Platzhalterfeld.

- [ScummC-Stringlexer](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_lexer.c#L91-L155)
  erkennt nur ausdrücklich eingefügte Variablenreferenzen. Die [Stringbeschreibung](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/strings/index.html#L6-L14)
  unterscheidet Zahl, Verbname und Objektname. Der Editor soll die
  Variable aus vorhandenen gültigen Spielwerten auswählen. Nur diese
  Referenz wird als native Substitution kodiert. Das normale Literal-
  Escaping für Prozent, Anführungszeichen und Backslash bleibt bestehen.
- [ScummVM v2.8](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/string.cpp#L1448-L1472)
  ersetzt den numerischen Verweis beim Ausgeben, nicht beim Kompilieren.
  Die [Dezimalumwandlung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/string.cpp#L1588-L1606)
  kann vorzeichenbehaftete Werte ausgeben. Die vorhandene Kanalpuffer-
  Grenze auch nach der längsten Expansion einhalten, einschließlich NUL;
  den Literalfallback unverändert lassen. Normale Raummeldung zuerst;
  das Original-Bestätigungsfenster formatiert zusätzlich und ist nicht
  Teil dieser Grundabnahme.
- Wieder vorhandene Zahlenauswahl, Interaktion und Textausgabe benutzen.
  Für den ersten durchgehenden Pfad eine benannte Zahl auswählen. Eine
  benannte Aktion als Verbtext ist ein separates natives Anzeigeformat,
  kein Ersatz für die Hauptabnahme.

## Abnahme

In „Station 7“ den echten, gespeicherten Wert am Statuspult sichtbar machen.
Die gleiche Meldung in unverändertem ScummVM einmal mit 37 und einmal mit
-2 anzeigen. Ein echtes Prozentzeichen im Autorentext bleibt unverändert.
Speichern, bei 430 px öffnen, Desktop-/Handyexport vergleichen, beide
Station-7-Enden samt Kontrollspielstand bewahren. Keine handgeänderte
Exportdatei. Dieses Dokument bereitet Arbeit vor und behauptet noch
keinen neuen Studio-Nachweis.

## Nachweis im regulären Studio

In Station 7 wurde eine Raummeldung mit benannter Spielvariable, Text
davor und danach im normalen Editor erstellt, gespeichert und bei
430 px erneut geöffnet. Desktop- und Handyexport sind bytegleich:
`13ed209b39f23994c8b9ba8920280724496fc56d1ec0941a6e55d0195562b8df`.
[Studio- und Exportnachweis](https://github.com/nauen/adventure_studio/actions/runs/48407587535/artifacts/16335488684).

Unverändertes ScummVM zeigt in demselben Export zuerst „Pressure (100%):
37 bar“ und nach der Änderung der Spielvariable „Pressure (100%): -2 bar“.
Beide Ausgaben stimmen pixelgleich mit den getrennten statischen
Vergleichsmeldungen am selben Ort überein. Das Prozentzeichen bleibt
Text. Beide Enden und der Kontrollspielstand bleiben erhalten.
[ScummVM-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/48412493820/artifacts/16340395128).
