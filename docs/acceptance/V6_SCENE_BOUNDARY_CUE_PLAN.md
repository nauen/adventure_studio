# Spielablauf bei Szenenbeginn oder -ende starten

**Umgesetzt und geprüft (Teilnachweis für 2-V6).** Ein Spiel kann beispielsweise am Beginn
jeder nativen Zwischenszene einen gemeinsamen Spielwert setzen und am
Ende zurücksetzen. Dafür genügen die normalen Startauslöser eines
spielweiten Hintergrundablaufs. Kein Skripteditor und keine eigene
zweite Szenensteuerung.

Der gepinnte [ScummC-Header][variables] benennt zwei globale Slots.
[ScummVM][scummvm] ruft den Beginn beim Stapelaufbau und das Ende beim
echten Schließen des nativen Blocks auf. Escape setzt an einer
markierten Überspringstelle wieder ein; es ersetzt den End-Aufruf
nicht. Die vorhandenen [Eingabe-/Zeiger-Hooks][road] und der im Studio
gesondert verwaltete Modus müssen erhalten bleiben. Eine Routine
kann starten, aber eine wartende Routine muss vor der Szene bzw.
ihrer Fortsetzung nicht fertig sein. Gewaltsam abgebrochene Blöcke,
Verschachtelung und frei wählbare native Szenenargumente sind keine
Nachweise des ersten Umfangs.

## Nachweis im regulären Studio

[Der Browserlauf][studio] speicherte „Beim Beginn einer Zwischenszene“
und „Am Ende einer Zwischenszene“ im normalen Studio und öffnete die
Auswahl bei 430 px wieder. Beide Spielarchive sind bytegleich:
`b435fe165fa848e026a7c99f0d57910dfd8860099d9de40e36f0a0036be65c17`.

[Der native Lauf][replay] lädt genau diese Archive. In unverändertem
ScummVM sieht Station 7 sowohl im Normalweg als auch nach Escape
den Wert 0 vor der Szene, 1 am Beginn der Interaktion und 11 nach
dem Ende. Ein weiterer normaler Klick lässt den Wert bei 11.
Die Escape-Variante verwendet die ausdrücklich im Studio gesteuerte
Eingabe und den Zeiger. Nach ihr sind die normalen Klicks wieder
nutzbar. Beide bisherigen Spielenden und der Kontrollspielstand
bleiben erhalten.

[studio]: https://github.com/nauen/adventure_studio/actions/runs/49015061737/artifacts/16634226440
[replay]: https://github.com/nauen/adventure_studio/actions/runs/49017959533/artifacts/16635791476
[variables]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/include/scummVars6.s#L62-L65
[scummvm]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L1574-L1644
[road]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L379-L395
