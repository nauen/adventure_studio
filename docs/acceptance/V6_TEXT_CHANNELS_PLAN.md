# Station 7: Zwei Textausgaben ohne Figuren-Dialog

**Vorbereitung, keine Abnahme.** Nach der normalen Raummeldung bleiben
zwei getrennte Autorenaufgaben im selben Bereich:

- Eine Bildmeldung soll Text an einen festen Bildschirmpunkt zeichnen,
  ohne den normalen Sprech-/Untertitelstatus zu belegen. Im nativen
  Vorversuch `cursorPrintAt` und `cursorPrintLeft` zusammen mit
  `cursorPrint` prüfen: Position, reale Sichtdauer, Neuaufbau des Raumes
  und ob ein folgender Sprachtext unabhängig bleibt. Erst danach
  entscheiden, ob sich das als eigene Aktion oder als Anzeigeform
  derselben verständlichen Textaktion anbietet.
- Eine wichtige Meldung an einem Terminal soll vor der Folgeaktion
  quittiert werden. Für `sysPrint` die sichtbare Meldung im unmodifizierten
  Stock-Spiel feststellen, prüfen, dass der nächste Schritt noch nicht
  stattfindet, und ihn nach Bestätigen nachweisen. Nur wenn Escape ein
  anderes natives Ergebnis liefert, braucht das Studio eine Erklärung dafür.
- Statusfenster und Text im Bild nicht als Ersatz für die abgenommene
  Raummeldung verwenden. `dbgPrint` ist ein eigener Diagnosepfad und
  kein Text, den der Spieler sehen muss. Später normalen Protokollzugang
  prüfen, keinen Expertenmodus daraus machen.
- Eine kleine Station-7-Probe am Statusfeld reicht. Ausgangsprojekt
  unverändert, Test-Klicks im echten ScummVM, Folgeaktion beobachten,
  beide bisherigen Enden erhalten. Erst nach positivem nativen Nachweis
  Persistenz und regulären Editor desselben exportierten Spiels abnehmen.

[ScummC-Print-Familien](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L775-L780) ·
[V6-Auswahl der Kanäle](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2605-L2620) ·
[Bildaustext, Debug-Ausgabe und modales Fenster](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/string.cpp#L107-L167).
