# Spielablauf bei Szenenbeginn oder -ende starten

**Vorbereitung (2-V6).** Ein Spiel kann beispielsweise am Beginn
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

## Kleinster sichtbarer Nachweis

1. Zwei vorhandene Station-7-Hintergrundabläufe im normalen Editor
   auf Szenenbeginn und Szenenende stellen. Beide Optionen speichern,
   bei 430 px wieder öffnen und bytegleich exportieren.
2. Das Statuspult zeigt vor der Szene 0. Der Beginn ändert den Messwert
   um 1, das Ende um 10. Ein regulärer Interaktionsschritt liest
   innerhalb der Szene den Wert 1, danach zeigt das Pult 11.
3. In einer frischen Spielsitzung denselben Ablauf nach sichtbarem
   Beginn per Escape überspringen: Ende und normaler Klickpfad
   müssen ebenfalls 11 ergeben, ohne doppelten Auslöser. Eine
   normale Interaktion außerhalb einer Zwischenszene ändert den
   Messwert nicht.
4. Eine zweite, bereits autorierte Szene mit ausdrücklich
   verwaltetem Zeiger wiederholt beide Auslöser. Zeiger, Eingabe,
   beide Station-Enden und Kontrollspielstand bleiben erhalten.

Die Tests und dieser Plan ändern zunächst keinen Produktcode und
sind keine Aussage, dass die Autorenfunktion bereits vorhanden ist.

[variables]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/include/scummVars6.s#L62-L65
[scummvm]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L1574-L1644
[road]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L379-L395
