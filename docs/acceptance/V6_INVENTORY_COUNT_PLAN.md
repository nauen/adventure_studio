# Phase 2: Rätsel auf die Inventaranzahl reagieren lassen

**Vorbereitung, keine Abnahme.** Erst nach der Besitzbedingung in #635
umsetzen. Ein Autor kann in der üblichen Bedingungszeile „Anzahl im
Inventar“ wählen und dieselben verständlichen Vergleiche wie bei einem
Zähler verwenden. Kein eigenes Fenster und keine Spiegelvariable.
Diese Bedingung zählt einzelne, aktuell gehaltene Inventarobjekte;
sie ist weder Stapelgröße noch Inventarplatz.

## Kleinste vollständige Abnahme

1. Im unveränderten Leuchtturm den Werkstattausgang als zusätzlichen
   Auslöser fürs Ziehen nutzen. Zwei unterscheidbare Reaktionen für
   mindestens vier und höchstens drei Gegenstände anlegen. Rückweg
   und bestehende Regeln unverändert lassen.
2. Im regulären Editor speichern, erneut öffnen und Anzahl, Vergleich und
   Aktion an beiden Varianten prüfen. Exakt diese Datei nativ exportieren.
3. In unverändertem ScummVM am vorhandenen Rätsel den Mechanismus prüfen:
   Schlüssel und Notiz (2) → Draht und defekte Sicherung aufgenommen (4)
   → beide durch die reparierte Sicherung ersetzt (3). Jeder Zeitpunkt
   hat genau eine passende Reaktion, auch beim erneuten Besuch des
   Raums; beide alten Endläufe und Save/Load bleiben intakt.

ScummC v6 definiert [getInventoryCount](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L290-L294).
Der unveränderte Interpreter [zählt belegte Inventareinträge des gewählten Besitzers](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/object.cpp#L87-L96).
Studio soll für diesen Ablauf direkt `getInventoryCount(VAR_EGO)` nutzen.
Die bisherige automatische Seitennavigation bleibt getrennt.

Die zwei gezielten Tests auf diesem Vorbereitungsbranch verlangen
Roundtrip, tatsächlichen Export und eine abgelehnte Überschneidung bei
Grenzwert vier. Sie sind auf dem alten Stand erwartungsgemäß rot und
werden nicht separat integriert. Erlaubte Vergleichswerte aus
dem nativen 16-Bit-Ausdruck und der nichtnegativen Anzahl ableiten.
Vorhandene Besitzer-, Laufbox- und Soundbedingungen kompatibel lassen.
