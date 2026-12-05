# Phase 2: Die laufende Raummusik an einer anderen Stelle fortsetzen

Vorbereitung für eine spielbare Reaktion in Station 7. Unabhängig von
Musiklautstärke und Schleifen: Eine Interaktion setzt die Partitur an
einem späteren Schlag fort, ohne zum Anfang zurückzukehren. Der normale
Editor soll zwischen einem direkten Wechsel und einem musikalisch
vollständig wiederhergestellten Einstieg unterscheiden können. Begriffe
wie „SCC“ oder „Opcode“ gehören nicht in die Bedienung.

[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h)
hat zwei getrennte Befehle mit jeweils Sound, aktiver Spur, Schlag und
Tick. `imPlayerJump` (0x0107) springt im
[Player](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/imuse/imuse_player.cpp#L628-L636)
ohne MIDI-Ereignisse des übersprungenen Stücks erneut zu senden.
`imPlayerScan` (0x0108) stellt mit
[dem Scan-Pfad](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/imuse/imuse_player.cpp#L737-L766)
den musikalischen Zustand und gehaltene Noten bis zum Ziel wieder her.
Wie bei der Schleife müssen musikalische Schläge zur MIDI-Zeitbasis und
den nativen Einheiten passen. Die im Studio verwaltete Raummusik ist die
Quelle; für den ersten Beleg reicht eine eindeutige aktive Spur.

1. Dieselbe [originale Testpartitur](../../tests/test_station_imuse_position_fixture.py)
   in Station 7 laden. Bei Schlag 7 beginnt nach einem Instrumentwechsel
   ein langer Ton, der bis Schlag 17 reicht. Schlag 11 liegt mitten im Ton
   und enthält bewusst kein eigenes MIDI-Ereignis. Schlag 17 beginnt mit
   einer anderen Tonhöhe.
2. Kontrolle ohne Interaktion; danach je eine regulär erstellte Variante
   für Direktwechsel und für Fortsetzung mit gehaltenen Noten. Vor dem
   langen Ton auslösen. An Schlag 11 darf der direkte Sprung den
   übersprungenen Ton nicht erfinden; der wiederhergestellte Einstieg
   muss ihn ohne Warten hörbar machen. Beide Varianten müssen anschließend
   die neue Tonhöhe ungefähr drei Sekunden nach Auslösung erreichen. So
   bestehen weder ein Neustart noch eine bloße Lautstärkeänderung die Probe.
3. Im normalen Editor speichern, erneut öffnen und das genau verlinkte
   Spiel in unverändertem ScummVM prüfen. Beide vorhandenen Endpfade
   bleiben erhalten. Einen expliziten Escape-Fall separat prüfen: Wird
   der Wechsel übersprungen, ist die Zielstelle trotzdem erreichbar;
   wurde er schon ausgeführt, nicht ungefragt denselben Punkt neu starten.
   Gegenüber belegter Schleifenfreigabe den Positionswechsel einzeln
   zuordnen und keinen anderen iMUSE-Befehl mitrechnen.

## Kleine RED-Tests vor der Umsetzung

[Editor-/Compiler-Vertrag](../../tests/test_native_music_position.py) auf
dem unveränderten Produktstand geprüft: Beide Aktionen fehlen und wurden
mit „Unbekannter Aktionstyp“ abgewiesen. Die Tests verlangen getrennte
Befehle, unveränderte gespeicherte Werte und die Escape-Regel. Ein lokales
Flag pro Verbkontext soll nur den letzten noch nicht ausgeführten Wechsel
abschließen. Eine bereits erreichte Stelle darf beim Überspringen nicht
erneut aufgefrischt werden. Die Flag-Scope-Logik bleibt innerhalb
der vorhandenen nativen Verbdeklarationen, ohne Projektvariable.
 
## Kandidat: Autorenweg und Export implementiert, Abnahme läuft

Im normalen Aktionenfeld gibt es „Musik zu Schlag springen“ und „Musik
bei Schlag fortsetzen“, jeweils mit Zielschlag. Der vorhandene Takt-
Umrechner berücksichtigt die MIDI-Zeitbasis. Der letzte ggf. nötige
Positionswechsel wird im Escape-Zweig nur ausgeführt, wenn der
Normalzweig ihn noch nicht erreicht hat; ein späterer Musikstopp
gewinnt. Beide Varianten speichern den Schlag und die jeweilige
Bedeutung, kein Eingriff in Exportdateien.

Die gezielte Browserprobe schreibt beide Aktionen in dasselbe
Station-7-Projekt. Die ScummVM-Probe unterscheidet den direkten Sprung
vom wiederhergestellten gehaltenen Ton, Escape vor bzw. nach dem
Wechsel und einen eventuell verspäteten Folgeton. Bis zu diesem
Nachweis ist keine Funktion abgenommen; weitere MIDI-Spuren und
Teil-Schläge bleiben offen.
