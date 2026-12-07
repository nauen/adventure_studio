# Figur im Lauf anhalten: Grenze des nativen v6-Interpreterpfads

ScummC führt `actorFreeze` und `actorUnfreeze` in seiner gemeinsamen
v6/v7-Tabelle. Das ist noch kein Beleg dafür, dass der Classic-v6-Actor
physisch anhält. Im [v6-Opcode-Handler](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2164-L2169)
setzen oder löschen die beiden Befehle das Bit `MF_FROZEN`.
[Die Auswahl des Bewegungspfads](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/scumm.cpp#L1748-L1761)
verwendet im Classic-v6-Ziel den normalen Actor. Nur
[der v7-Bewegungspfad](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/actor.cpp#L1355-L1367)
prüft das Bit vor dem normalen Laufen.

[Stock-ScummVM-Gegenprobe](https://github.com/nauen/adventure_studio/actions/runs/47871439301/artifacts/16082717332):
Zwei ScummC-v6-Prüfspiele führen dieselbe bekannte Figur auf
derselben Route. Ein sichtbarer Farbumschlag bestätigt, dass die
Variante mit `actorFreeze` das echte `0x80`-Bit beim Start gesetzt hat.
Danach läuft die Figur im Beobachtungsfenster rund 26 native Pixel;
die Kontrolle ohne diesen Befehl läuft rund 28. Das Zeitfenster endet
vor der Freigabe. Damit ist das Setzen des Bits nachgewiesen, aber die
behauptete Laufpause fehlt im geprüften Classic-v6-Profil.

Das ist weder ein fehlender Knopf noch ein Grund, v7 vorauszusetzen.
Eine gewünschte sichtbare Pause kann durch zwei sichtbare Bewegungs-
abschnitte mit einem Wartepunkt gestaltet werden. Das ist keine
Rückwärtszusage, einen beliebigen alten Pfad transparent fortzusetzen.
Die Wirkung des gelöschten Bits und andere Varianten sind getrennt zu
prüfen. Der Diagnose-Quelltext ist kein neuer Studio-Autorenpfad und
keine Produktabnahme.
