# ST06: belegten Timeline-Ablauf übernehmen, ohne ihn neu zu erfinden

**Nur Vorbereitung.** Phase 3 bleibt bis zur nötigen Phase-2-Abnahme
zurückgestellt. ST06 ist nicht auf main und wird nicht als abgenommen
gezählt. Das ist eine kurze Übergabe für den bereits vorhandenen
Timeline-Ablauf, keine neue Funktionsplanung.

## Welcher Stand geprüft ist

Der [vollständige Chrome-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47506019987/artifacts/15926667689)
hat Kamera, Wartepunkt, Figur und Ton im normalen Timeline-Editor
bearbeitet. [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47506019987/artifacts/15927168842)
spielte exakt diesen Kandidaten samt Kontrollprojekt, normal und mit
Escape. Gehaltener Shot X480 → X472, 6,084 → 9,117 Sekunden, Pilotin
X503,75 → X499,75. Der Ersatzton 1250 Hz war in beiden Wegen
nachgewiesen; beide ursprünglichen Enden blieben erreichbar.
Die [erneute Browserprüfung am 07.12.](https://github.com/nauen/adventure_studio/actions/runs/47784075420/artifacts/16043587066)
erzeugte dieselben ZIPs. Kandidat SHA-256
`d634b36e1e1fc14ddd208e7fad4f107bc7ba61fc7bd3c894b30be2d265c2aa1e`,
Kontrolle `b62be5e1307e7b5c420b0e34edf2881702a105712ed355fc6cabc2fc3a10ae2f`.
Diese Evidenz ist ein Ausgangspunkt, keine Abnahme eines späteren Standes.

## Schmaler Integrationsweg

1. Nur den einzelnen [Timeline-Overlay-Commit][overlay] übernehmen.
   Nicht den gesamten alten Vorbereitungszweig zusammenführen: Sein
   zusätzlicher Musik-Commit ist auf main bereits durch neuere
   Produktarbeit abgedeckt. Bei einem Vergleich am 10.12. waren es
   13 Overlay-Dateien; nur die zwei bereits vorhandenen Produktdateien
   brauchen den eigentlichen Dreiwege-Abgleich.
2. Dreiwege-Textprobe, main `7c108062b6ea6433f98ed118e7f0b162c480fd1d`, Elternstand des Overlays
   `8bb88fa2b29bf816cb0e40e8b4209cae479355b9`: `studio_gradio.py`
   überträgt sich ohne Textkonflikt. Im nativen Prüfhelfer
   `scumm_station_probe.py` sind es zwei kleine Konflikte, jeweils
   unabhängige Parameter am selben Ort: in der Signatur sowohl
   `engine_debug=False` als auch `capture_rate=None` behalten.
   Beide getrennten ScummVM-Optionen an die unveränderte Kommandozeile
   übergeben (Debug-Flag und geprüfte, nur auf Wunsch gesetzte
   Aufnahmefrequenz). Die Produktlogik dafür nicht anpassen.
3. Gezielt die vorhandenen Projektions-/Orakel-/Figurton-Tests und die
   normale Timeline-Browserprüfung ausführen. Kandidat und Kontrolle
   über die normale Oberfläche speichern, erneut öffnen und verlinken.
   Nur wenn die aktuellen Browser-ZIPs und inneren Dateien exakt den
   oben dokumentierten Prüfpaketen entsprechen, den bestehenden
   Stock-Nachweis wiederverwenden. Bei jeder echten Exportänderung die
   gezielte Timeline-Spielprüfung mit genau diesen neuen Dateien und
   beiden Endpfaden ausführen. Keine tägliche Vollregression als
   zusätzliche Wartephase für unveränderte Artefakte einführen.

Nicht erneut zwischenzeitlich auf jedem main-Stand portieren. Den alten
Originalnachweis behalten und die zwei Eintrittspunkte einmal direkt
vor der tatsächlichen, zulässigen Integration gegen dann aktuelles main
prüfen.

[overlay]: https://github.com/nauen/adventure_studio/commit/0fb3f096d85c3b5fb3633530f0298c6821656946
