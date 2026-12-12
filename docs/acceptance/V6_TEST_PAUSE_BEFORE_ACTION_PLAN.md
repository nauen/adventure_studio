# Im Testspiel vor einer Rätselaktion anhalten

**Umgesetzt und geprüft (Teilnachweis für 2-V6).** In der vorhandenen Ansicht
„Testspiel prüfen“ lässt sich nach Auswahl der Interaktion direkt wählen,
ob das Testspiel davor oder danach anhält. „Nach der Aktion“ bleibt
Standard. Beide Spielwert-Messungen bleiben erhalten. Weder das Projekt
noch das normale Spielpaket enthalten Einstellungen oder Messmarken des
Testspiels.

[ScummCs Prototyp-Debugger](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scvm.c#L452-L480)
setzt Haltepunkte an Skriptpositionen. Das Studio verwendet die vorhandenen
benannten Interaktionen und ein natives Bestätigungsfenster. Das ist kein
beliebiges VM-Einzelschrittverfahren oder Prozessstopp. Die Änderung setzt
auf dem existierenden Messpunkt auf, ohne einen Expertenmodus zu öffnen.

## Nachweis im regulären Studio

[Browser- und Stock-ScummVM-Lauf 49024343192][beleg], Job 150793210892,
am Produktstand `8269cc4` (der Diagnose-Commit ergänzt ausschließlich
den Workflow). 16 gezielte Tests prüfen unter anderem, dass bei einzelnen
und gebündelten Messwerten nur der Halt verschoben wird.

Im normalen Studio **Schließen** am Statusfeld in Station 7 gewählt
und die Prüfung **Vor der Aktion** eingestellt. Eine andere Aktion
hält nicht an. Beim Haltepunkt ist Pressure **0**; das Bestätigungsfenster
bleibt sichtbar und der Nachher-Messwert erscheint erst nach Enter.
Beim Fortsetzen wird Pressure genau einmal auf **1** erhöht. Beide
Werte erscheinen nach Upload des nativen Protokolls im Studio.

Projekt vor, nach und bei 430 px unverändert (SHA-256
`f36460dc71560275e176ae3208abcb32d04a7edcd35f11c4a50dc65a959fd86a`).
Normale Spiel-ZIPs sind am Desktop und bei 430 px bytegleich (SHA-256
`0262bf0b8dbb3a348af3c9e3ce974623ad860e8ac67cc5a459970c6a980e1e80`),
frei von Testmarken und in unverändertem ScummVM mitsamt beiden
bisherigen Enden und unverändertem Kontrollspielstand geprüft.

[beleg]: https://github.com/nauen/adventure_studio/actions/runs/49024343192/artifacts/16638496592
