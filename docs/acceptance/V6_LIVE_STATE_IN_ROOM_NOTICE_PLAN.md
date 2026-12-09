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
