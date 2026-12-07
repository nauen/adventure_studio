# Raumkamera: Pausen oberhalb der bisherigen Zehn-Sekunden-Grenze

Eine Kamerapause vor dem Schwenk kann auf einen längeren Ton oder
eine bewusst ruhige Einstellung abgestimmt werden. Dafür soll der
Autor im vorhandenen Raumkamera-Editor dieselbe Haltekarte benutzen,
nicht mehrere kurze Pausen als Umweg anlegen. Die aktuelle Ablehnung
ab 601 Ticks stammt aus Modell und Eingabeparser, nicht aus v6.

- [ScummC legt den unmittelbaren Operanden in höchstens 16 Bit ab](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L201-L215).
  [ScummVM liest den Push mit Vorzeichen](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L485-L491),
  [wandelt den Wert bei delay aber ausdrücklich in uint16 um](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2564-L2569).
  Damit kann ein einzelner positiver Haltewert 1–65.535 Ticks betragen.
  Keine stillschweigende Kürzung, kein Überlauf auf 0. Eine angehängte
  zweite Warteoperation ist ein separater Ablauf, kein Eingabelimit der
  bestehenden Haltekarte.
- Kleiner Modell-/Exporttest an 601 und 65.535. 65.536 gezielt
  abweisen; alten gespeicherten Wert 120 unverändert lesen.
- Im regulären Leuchtturm den Halteschritt von 120 auf 660 ändern,
  speichern, auf dem Handy wieder öffnen und exportieren. Der
  bytegleiche Export zeigt die kurze ursprüngliche bzw. die längere
  statische Einstellung am selben Bildausschnitt vor demselben
  Schwenk. Am längeren Wartepunkt innerhalb eines realistischen
  Zeitfensters messen, nicht den Höchstwert in Echtzeit abwarten.
  Alte Rückwege und Endlauf unverändert halten.
- Sichtbar machen, dass die Raumkamera bis zur nächsten Einstellung
  wartet; nicht behaupten, dass alle Eingaben während des Raumstarts
  weiterlaufen. Parallele Eingaben gehören in die bestehenden
  Hintergrundabläufe und sind kein Teil dieses Tests.

Vorbereitet, noch nicht umgesetzt oder abgenommen.
