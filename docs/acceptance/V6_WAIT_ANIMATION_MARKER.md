# Station 7: Ein laufender Ablauf wartet auf das Signal einer Figur

Autorinnen sollen die zweite Aktion am Servicefeld nach der tatsächlichen
Signalpose ausführen lassen. Die Wartezeit bleibt richtig, wenn der
Animationsrhythmus geändert wird. Keine auf das erste Tempo abgestimmte
Pause und keine manuell gespiegelte Spielvariable.

Im regulären Interaktionseditor **Auf Animationsmarker warten** wählen,
Figur, erreichte Markerzahl und maximale Wartezeit einstellen. Die
Sequenz läuft weiter, sobald der Marker erreicht ist, die Figur den Raum
verlässt oder die Wartezeit verstreicht. Der letzte Fall verhindert eine
blockierte Szene, wenn eine Animation geändert oder unterbrochen wurde.
Ein bereits erreichter Marker wartet nicht erneut. Bei einer
überspringbaren Sequenz überspringt Escape auch den Wartepunkt und zeigt
denselben erforderlichen Endzustand.

Abnahme am bestehenden Station-7-Projekt: die Service-Signalanimation
zweimal mit verschiedenen Tempi starten, danach auf ihren zweiten Marker
warten und erst dann eine Raumreaktion auslösen. Eine separate unerreichbare
Schwelle muss nach der gewählten Frist freigeben. Änderungen im normalen
Studio speichern, frisch öffnen und exakt den Browserexport in unverändertem
ScummVM spielen. Beide bisherigen Spielenden und den Speicherprüfpunkt
erhalten. Kein Ersatz für Timeline-Gesamtabnahme oder andere Animationstypen.

Der Export liest das native [`VAR_TIMER`-Delta pro Bild](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/scumm.cpp#L2615-L2620)
statt Bilder zu zählen. Die Obergrenze des einzeln übergebenen
Sekundenwerts folgt dem vorzeichenbehafteten
[ScummC-Wortliteral](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/script_v6.cpp#L489-L491);
die Berechnung in Ticks geschieht erst im Skript.

## Nachweis

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47640317839/artifacts/15984530434) hat drei Wartepunkte und ihre Folgeaktionen
im normalen Interaktionseditor angelegt, gespeichert, neu geöffnet und
über das sichtbare Studio-Element exportiert. Projekt-SHA-256:
`8c5522a11d2655190b757e3c92d98ee3e8490614a9ea2d93e04d1f10a239b494`.
ZIP-SHA-256: `2eb1528c111f6d117119d004d0c64f599bba693701c0537b19515297483aca57`.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47640317839/artifacts/15984716003) hat genau diese .000/.001-Dateien
gespielt. Bei schneller Animation wurde die neue Farbe mit dem zweiten
Marker nach 1,58 s sichtbar, bei langsamer Animation ebenfalls am Marker
nach 4,80 s. Bei unerreichbarem Marker 3 wurde der nächste Schritt nach
2,02 s ausgeführt. Escape erreichte denselben Endzustand nach 0,27 s,
bevor der Marker erschien. Beide bisherigen Spielenden und der bestehende
Speicherprüfpunkt blieben unverändert.

Der Raum-Austritt der Figur ist im erzeugten Ausdruck abgesichert, hier
aber nicht als eigener Laufzeitfall geprüft. Dies belegt weder allgemeine
Skript-Wartepunkte noch die visuelle Timeline als Ganzes.
