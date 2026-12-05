# Station 7: Ein Rätsel reagiert auf die Blickrichtung einer Figur

Nachgewiesener Teilablauf für **2-V6**; die vollständige Abdeckung bleibt offen. Kein weiterer Statuswert: Benannte Figur und
Himmelsrichtung im normalen Interaktionseditor wählen. Eine abwesende
Figur löst keine der Varianten aus. Eine andere als die ausgewählte
Richtung löst diese Variante nicht aus.

- [ScummC getObjectNewDir (0xED)](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h)
  und [Stock ScummVM v2.8](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1697-L1699)
  lesen die neue Richtungsdarstellung. Die vorhandene Aktion „Actor
  drehen“ verwendet bereits die Himmelsrichtungen. Nicht still auf
  das Altformat von getObjectDir oder die beim Laden gespeicherte
  Startrichtung ausweichen.
- Eine Bedienung richtet den Wartungsroboter nach Osten oder Westen,
  eine unabhängige Bedienung prüft die Richtung. Dieselbe Raumposition
  und dieselbe Figur, ohne Alarm-Push, Laufweg, Timer oder Spiegelvariable.
  Für den Nachweis ein im normalen Kostümeditor sichtbares asymmetrisches
  Merkmal oder eine bereits sichtbar asymmetrische Figur verwenden: Farbe
  allein belegt sonst den Ablauf, aber nicht die geänderte Blickrichtung.
- Speichern, erneut öffnen und das verlinkte Projekt in Stock ScummVM
  prüfen: West, Ost, zurück nach West. Eine dritte Ausrichtung löst keine
  der zwei Alternativen aus. Frühere Station-Interaktionen und beide
  Endläufe separat prüfen.
- Native Repräsentationen jenseits der vier Himmelsrichtungen und
  Objekt-/Hotspot-Richtung nur nach eigener Prüfung als abgedeckt führen.

## Abnahme

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47480614383/job/145550394650)
legt West und Ost im regulären Editor an und öffnet beide Varianten nach dem
Speichern erneut. [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47480614383/job/145553663021)
verwendet exakt dieselben verlinkten Bytes. Bei unveränderter Figurenposition
bestätigt die jeweilige Kostümpose West → Ost → Nord → West unabhängig
vom Interaktionsmarker. Nord löst keinen der Zweige aus. Beide bisherigen
Endläufe enden korrekt. Die vorbereitete Kostümgrafik dient als Messzeuge;
sie ist nicht Gegenstand der Browser-Abnahme.
