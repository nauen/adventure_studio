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
