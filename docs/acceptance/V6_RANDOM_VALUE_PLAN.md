# Station 7: Ein Rätsel kann einen Zufallswert verwenden

**Vorbereitung, keine Abnahme.** Einen Zufallswert in eine vorhandene
Spielvariable schreiben; danach wirken dieselben Interaktionsbedingungen
wie bei einer statischen Zuweisung. Kein neues Skript- oder Expertensystem.

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L261-L266)
  bietet `getRandomNumber` für 0 bis Obergrenze und
  `getRandomNumberRange` für zwei inklusive Grenzen. Der [v6-Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1526-L1540)
  verwendet einen 15-Bit-Ziehungswert. Gültige einzelne Grenzen sind nicht
  dasselbe wie eine vollständig erreichbare Spannweite; obere Werte
  eines zu breiten Bereichs nicht fälschlich als möglich anbieten.
- Gleiche Grenzen liefern sicher genau einen Wert. Der kleine
  Stock-Test prüft 0 und −1 als feste Werte und beobachtet für je 96
  Ziehungen alle drei Ergebnisse der Bereiche 0…2 und −2…0, ohne Ausreißer.
  Das ist ein Laufzeitzeuge für den Wertebereich, kein Gleichverteilungstest.
- `pickOneOf` und `pickOneOfDefault` lesen nach vorgegebenem Index, sie
  ziehen laut [Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3243-L3266)
  keinen Zufall. `shuffle` mischt eine Liste und braucht einen eigenen
  Autorenablauf. Diese Funktionen nicht durch einen Test für Zufallszahlen
  fälschlich als abgedeckt markieren.

[Quellprobe in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47675680255/artifacts/15999201248)
zeigt die erlaubten Ergebnisse beider Bereiche sowie die beiden festen
Grenzen. Die ursprünglichen Enden und der Kontrollspielstand bleiben
erhalten. Die ausgelöste Textmeldung steht für geprüfte Ergebnisse, nicht
für eine Gleichverteilung. Der reguläre Studio-Autorenablauf wird separat
geprüft, einschließlich Escape.

Ist eine Sequenz überspringbar, hält der Export fest, wie viele ihrer
Variablenaktionen bereits ausgeführt wurden. Escape führt nur noch offene
Variablenaktionen in der festgelegten Reihenfolge aus. Ein bereits
gezogener Wert wird nicht neu ausgelost.
