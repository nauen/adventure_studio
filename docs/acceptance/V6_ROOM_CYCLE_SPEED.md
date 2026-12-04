# V6-Autorenweg: vorhandene Farbzyklen im Spiel steuern

Ein Hotspot kann die Bewegung eines vorhandenen Farbzyklus im selben
Raum anhalten oder wieder in Gang setzen. Der Schritt speichert den
Namen des Zyklus und den Wert; den nativen Slot erhält er beim Export
aus derselben Reihenfolge wie der geprüfte CYCL-Raumabschnitt.

[ScummC setzt mit `setRoomCycleDelay`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/setRoomCycleDelay.xml)
zwei Zahlen ein. [Stock ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp)
berechnet außer bei Null `16384 / (Wert * 76)` mit ganzzahliger
Division; Null Ticks deaktivieren den Zyklus. Wert 4 ergibt 53 Ticks,
27 ergibt 7, und Werte ab 216 pausieren durch Rundung ebenfalls.
Anhalten friert die momentanen Farben ein. Wiederanlaufen setzt weder
den bisherigen Zähler noch die Farben zurück. Nach einem echten
Raumwechsel lädt der Interpreter die gespeicherte Raumpalette neu.
Erneutes Starten verspricht daher keinen willkürlichen Phasenwechsel.

**Abnahme im vorhandenen Leuchtturm-Hafen:** Die zuvor belegte
Wasseranimation `Wasser` (Plätze 18–21) bleibt beim Eintritt aktiv.
Für `Door / Pull` (im bestehenden Projekt unbelegt) im Studio
Anhalten → sichtbare Pause → Fortsetzen authorieren. Die Vorschau
des Steuerschritts benennt die resultierenden Ticks; Projekt speichern,
neu öffnen und exakt dieses Spiel exportieren. In Stock ScummVM
zuerst Bewegung, dann konstante Wasserpixel und danach wieder
mindestens drei Rampenfarben an diesen Pixeln beobachten; der
Himmel bleibt gleich. Escape überspringt die Pause und setzt den
letzten vorgesehenen Geschwindigkeitswert, nicht eine bestimmte
momentane Farbe. Beide bestehenden Endläufe bleiben unverändert.

Der Studio-Schritt und sein Projekt-Roundtrip sind implementiert.
Beim Umbenennen bleiben gebundene Schritte gültig; Löschen meldet
abhängige Interaktionen. Eine kompatible Story-Synchronisierung
behält Farbzyklen auch ohne manuell importierte Raumgrafik.
[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47251394987/artifacts/15802086820) belegt Auswahl, Tick-Vorschau, Speicherung,
Wiederöffnung und Export. Im [exakt gleichen Spiel in Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47251394987/artifacts/15801403350)
blieben drei Wasserpixel während der normalen Messung mindestens 1,479 s
unverändert, danach kehrten drei messbare Rampenfarben zurück. Nach
Escape waren wieder drei Farben innerhalb von 0,388 s erkennbar.
Der Himmel blieb unverändert. Beide ursprünglichen Endläufe endeten
mit Exitcode 0. Nur die geprüften Geschwindigkeiten und das konkrete
Laufzeitprofil sind damit abgenommen.
