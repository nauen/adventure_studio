# Rätselmusik an einer eingebetteten Marke verzweigen

**Musik an einer Verzweigungsmarke umleiten** im normalen Interaktionseditor
auswählen, das bereits laufende Stück und eine Nummer von 1 bis 127 angeben.
Der Editor zeigt die vorhandenen Nummern beim Titel. Die Nummer wird
vorgemerkt: Das Stück läuft bis zum passenden eingebetteten Ereignis normal
weiter. Weder der Schritt selbst noch die Umleitung startet das Intro erneut.

## Nachweis im normalen Studio

[Vorher](https://github.com/nauen/adventure_studio/actions/runs/50148340909):
Eine importierte Datei enthält zwei echte Verzweigungen; der Autorenschritt
fehlt im normalen Chrome-Editor.

[Station-7-Studioexport und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/50155896857/artifacts/17165480216):
Desktop und Handy (430 px) speichern, öffnen und exportieren bytegleich.
Das exakt gleiche ZIP spielt bei den Marken 1 und 2 zu C5 (523 Hz) und
G5 (784 Hz) weiter. Die absichtlich falsche Marke 3 lässt die normale
Fortsetzung E4 (330 Hz) hören. Vor der Marke hören alle drei Aufnahmen
dieselbe Einleitung. Die drei Fortsetzungen setzen 2,05 Sekunden nach
Beginn ein; das Intro wiederholt sich nicht. Beide Station-7-Enden und
der Kontrollspielstand sind unverändert.

[15 gezielte Tests](https://github.com/nauen/adventure_studio/actions/runs/50157794304/job/154672250624) prüfen unter anderem die Unterscheidung
von sofortigem Sprung und vorgemerkter Verzweigung, die zulässige
Nummer, das erneute Öffnen sowie zwei Varianten derselben Interaktion
(Spielwert `PuzzleMusicMode` gleich 2 oder sonst).

## Umfang

Vorausgesetzt wird eine klassische Standard-MIDI-Datei mit einer Spur
und einem eingebetteten bedingten Sprungereignis. Die Interaktion darf nicht
überspringbar sein. Andere Ereignisarten, Spurformate und ein Spielstand
mit bereits vorgemerkter Marke sind nicht Teil dieser Abnahme.
