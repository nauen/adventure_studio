# Laufende Ansage bei einem Spielereignis sofort beenden

Eine Warnung kann nach einem Zustandswechsel bereits falsch sein,
obwohl sie auf dem Bildschirm noch angezeigt wird. In einem normalen
Hintergrundablauf „Laufenden Dialog oder Meldung beenden“ wählen,
gegebenenfalls im Abschnitt „Beim Stoppen“. Der Schritt hat keine
Sprecherwahl und keine Wartezeit. Ist nichts auf dem gemeinsamen
Sprachkanal aktiv, geht der Ablauf unverändert weiter.

Der [ScummC-Befehl](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h)
`stopTalking` ruft in [ScummVM v6](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp)
die native Stopproutine auf. Keine Bildtexte, Bestätigungsdialoge,
Musik oder unabhängigen Geräuschspuren damit gleichsetzen.

Im Station-7-Test soll dieselbe Ansage einmal natürlich enden und
einmal durch einen im regulären Studio hinzugefügten Schritt früher
verschwinden. Ohne aktive Ansage soll die Folgeaktion trotzdem laufen.
Desktop und Handy müssen dasselbe Projekt und dieselben Spieldateien
liefern. Beide Spielenden und der Kontrollspielstand bleiben erhalten.
