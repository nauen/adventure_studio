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

Mit „Dialog“ ist hier die gerade laufende Sprechzeile gemeint, nicht
das gesamte Gespräch oder eine ausstehende Antwortauswahl.

## Nachweis im regulären Studio

[Station 7 am Desktop, Handy und in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49257611999/artifacts/16737336667).
Dieselbe Warnung blieb ohne Abbruch noch 4,79 Sekunden sichtbar,
mit dem Studio-Schritt noch 1,80 Sekunden. Die Folgeaktion lief
auch ohne aktive Ansage. Projekt und Spiel-ZIP waren am Desktop
und Handy bytegleich. Beide Spielenden und der Kontrollspielstand
blieben erhalten. Ein ausdrücklich abgebrochener VOC-Ton in diesem
neuen Autorenpfad ist noch nicht separat geprüft.
