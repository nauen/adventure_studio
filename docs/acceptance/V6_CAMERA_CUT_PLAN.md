# Leuchtturm: Blickwechsel schneiden und sichtbar schwenken

Im normalen Interaktionseditor der Hafentür einen dramaturgischen
Blickwechsel hinzufügen. „Kamera direkt setzen“ und „Kamera schwenken“
verwenden dieselbe grafische Zielauswahl. Der direkte Schnitt stellt in
v6 den horizontalen Ausschnitt ohne Fahrt ein und beendet den vorherigen
Folgemodus. Kein Video und kein neues Kameraformat. Den Endausschnitt
auch beim Vorzeitig-Beenden mit Escape wiederherstellen.

[ScummVM v2.8: v6-Opcode](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1282-L1294)
und [Kamera im normalen Modus](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/camera.cpp#L31-L50).

Abnahme: Charakteristische Pixel des vorhandenen Hafenbildes geben die
tatsächliche Bildmitte an. X160 → X480 ohne Zwischenbild, dann mehrere
sichtbare Zwischenpositionen bis X240, anschließend Schnitt auf X160.
Wiederholen, bei X480 per Escape überspringen, direkt wieder X160.
Regulär speichern, erneut öffnen und genau diesen verlinkten Export
in unverändertem ScummVM prüfen. Beide vorhandenen Endläufe bleiben erhalten.
