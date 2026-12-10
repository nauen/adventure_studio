# Einen Ablauf für Spielbilder warten lassen

Der normale Editor wartet heute in ganzen Sekunden oder bis zu einem
konkreten Ereignis. Eine Animation, die nach einer festen Anzahl
Spielbilder weiterlaufen soll, bekommt eine zweite normale Warteaktion.
Diese zählt Durchläufe des Spielablaufs, nicht Wandzeit und nicht die
Bildwiederholrate des Monitors.

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L898-L902)
  schreibt `breakXTimes` als v6-Opcode 0xCA. Stock
  [ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3229-L3241)
  zählt die Schleifendurchläufe im aktiven Skript. Der Slot verwendet einen
  vorzeichenlosen 16-Bit-Zähler. Nicht aus Versehen auf 32.767 begrenzen:
  den gesamten echten Bereich sowie die Behandlung von Null am gepinnten
  Compiler und Interpreter belegen.
- Den vorhandenen Interaktions- und Raumablauf-Editor wiederverwenden; die Eingabe
  ausdrücklich als „Spielbilder“ beschriften. Bei Escape muss ein
  übersprungener Wartepunkt das bereits abgenommene Ende erhalten.
  Kein zweites Timing-System, kein Expertenmodus.
- Gezielter Nachweis in Station 7: Ein unabhängiger kurzer Hintergrundablauf
  schreitet weiter, während die Interaktion eine bestimmte Zahl ihrer
  Spielbilder wartet. Konkrete Fortschrittszählung vor/nach der Wartezeit
  statt einer unsicheren Schätzung in Millisekunden. Zusätzlich 32.768
  und 65.535 im kompilierten Operanden prüfen, nicht in Echtzeit abwarten.
  Normal speichern, bei 430 px wieder öffnen und denselben Export
  in unverändertem ScummVM spielen.

Escape versetzt den Skriptzeiger in den eigenen Endpfad. Es setzt
[den Framezähler nicht zurück](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script.cpp#L1571-L1588);
deshalb dort keinen zweiten `breakXTimes` starten. Neue Interaktionen
[beginnen mit einem leeren Slot-Zähler](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script.cpp#L122-L135).
Im kleinen Spieltest muss nach Escape eine neue Interaktion mit kürzerem
Wert korrekt warten und ihre Aktion erreichen.

## Nachweis im regulären Studio

Drei Warteaktionen im normalen Interaktionseditor bearbeitet, gespeichert
und bei 430 px wieder geöffnet. Unverändertes ScummVM zeigt zwischen den
Warteaktionen mit 1 und 13 Spielbildern genau zwölf zusätzliche Durchläufe
eines unabhängigen Hintergrundablaufs. Der übersprungene Ablauf erreicht
seinen Endzustand; danach zählt eine neu gestartete Warteaktion wieder
korrekt. Der Probelauf lässt die Alarmquittierung unverändert; beide
Station-7-Enden und der Kontrollspielstand bestehen.

Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48451974433/artifacts/16358091188) enthält das gespeicherte Projekt, beide
bytegleichen Exporte (SHA-256 `e7c8b116e527b2eaacb5abca4a58dd7e5fa00499bfae7719814ab54fd60854be`), die native
Zählung und die verlinkten 16-Bit-Operanden 32.768 und 65.535. Die
Höchstwerte wurden nicht in Echtzeit abgespielt.
