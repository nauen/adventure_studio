# Einen Spielwert nur beim Teststart vorbelegen

**Separates Testspiel.** Ein Autor soll denselben
Testpunkt mit anderem Ausgangswert erreichen können, ohne die
Spielregeln oder Projektdatei vorübergehend umzubauen. Unter
„Testspiel prüfen“ einen vorhandenen Spielwert und eine ganze Zahl
wählen. Der gewöhnliche Export und der Story-Start bleiben
unverändert. Kein Eingriff in Spielstände und keine zusätzliche
Runtime.

[ScummC scvm](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scvm.c#L1160-L1184)
übergibt einen Boot-Parameter. [Unverändertes ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/scumm.cpp)
gibt ihn als ersten Parameter an Skript 1 weiter. Die geprüfte
[ScummC-Spielvorlage](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc)
nimmt den Parameter in der nativen Hauptfunktion an. Nur beim
separaten Testpaket wird vor dem Eintritt in den ersten Raum der
bereits vorhandene Spielwert gesetzt; das Paket nennt die
tatsächlich gewählte Startzahl im Startbefehl.

**Abnahme:** Station 7 am Desktop und Handy öffnen, einen Druckwert
für den Teststart vorgeben und denselben Ablauf in beiden Ansichten
exportieren. Der normale Export vor und nach der Testeinstellung
bleibt bytegleich. Dasselbe Testpaket einmal mit der gewählten
Startzahl und einmal ohne Argument in unverändertem ScummVM
starten und am regulären Testpunkt den Wert vor und nach der
Spielaktion messen: −17 → −16 und 0 → 1. Beide Referenzenden und
der Kontrollspielstand bleiben im normalen Export erhalten.

## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48963262317/artifacts/16612581101):
Station 7 am Desktop (1440 px) und Handy (430 px) frisch geöffnet.
Alle drei normalen Exporte (vor der Auswahl und danach an beiden
Breiten) sind bytegleich. Die Testpakete enthalten dieselbe Projektdatei
und denselben Teststartwert; ihre getrennten Sitzungskennungen halten
die Messprotokolle auseinander. Dasselbe mobile Testpaket ergibt mit
`--boot-param=-17` −17 → −16 und ohne Argument 0 → 1. Andere
Interaktionen halten nicht an. Beide normalen Referenzenden und der
unveränderte Kontrollspielstand bleiben erhalten.
