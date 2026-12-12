# Im Testspiel vor einer Rätselaktion anhalten

**Teilfähigkeit für 2-V6, Prüfung offen.** In der vorhandenen Ansicht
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

**Aussagekräftiger Test:** Im regulären Editor den Zustand am Statusfeld in
Station 7 beobachten. Eine andere Aktion löst den Haltepunkt nicht aus.
Beim gewählten Zeitpunkt „Vor der Aktion“ wird 0 gemessen, und während des
offenen Bestätigungsfensters erscheint noch kein Nachher-Messwert.
Enter setzt fort; genau derselbe Spielwert ergibt danach 1 und beide
Messwerte erscheinen in der normalen Studio-Protokollansicht. Ein neuer
430-px-Browser öffnet die gespeicherte Projektdatei und exportiert dasselbe
normale Spielpaket; die vorhandenen Spielenden und der Kontrollspielstand
bleiben unverändert.
