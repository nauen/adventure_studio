# Geplante Spielaktionen abwarten oder abbrechen

Ein Hintergrundablauf kann auf eine bereits eingeplante Spielaktion
warten oder sie vor ihrem Abschluss verwerfen. Ein Beispiel: Die
Spielfigur läuft nach einem Klick noch zur Prüflampe; erst danach soll
ein paralleler Ablauf die nächste Szene beginnen. Wird vorher umgeschaltet,
soll keine alte, noch nicht ausgeführte Spielaktion nachträglich starten.

- [ScummC `doSentence`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L257-L260)
  plant eine normale Aktion aus Spielverb und Objekt ein. Im
  [gepinnten Standard-Inputhandler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L615-L652)
  wird dieser Weg bei Raum- oder Inventarklicks bereits intern verwendet.
  Das ist nicht dasselbe wie der direkte Auslöser einer Objektroutine:
  Die normale Befehlsausführung kann vorher einen Laufweg oder eine
  nötige Aufnahme ausführen.
- [`waitForSentence` in unverändertem v6](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2468-L2477)
  wartet auf die native Liste und den aktiven Befehlsablauf. Ist die
  Liste eingefroren und der Befehlsablauf nicht aktiv, wartet die VM
  nicht weiter. Nicht aus dem erwarteten Befehlsablauf selbst warten:
  Er würde auf sein eigenes Ende warten.
- [`stopSentence`](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2599-L2605)
  verwirft die native Liste, hält deren Befehlsablauf an und setzt
  den Klickzustand zurück. Das ist kein allgemeiner Stopp einer Figur
  oder jeder bereits gestarteten Szene. Die Vorlage führt getrennt
  `setActorStanding` aus, wenn ein Rechtsklick auch den Lauf anhalten
  soll; die getrennten Fähigkeiten im Studio erhalten.

## Kleinster sinnvoller Prüfzweig

Die [native Prüfszene](../../tests/fixtures/v6_queued_game_actions.scc)
vergleicht eine vollständig abgearbeitete Aktion mit einer zweiten
vorzeitig abgebrochenen. Die bestimmende unabhängige Routine muss
trotzdem fertig werden. Danach wählen Autoren im normalen
Hintergrundablauf „Auf geplante Spielaktionen warten“ oder
„Geplante Spielaktionen abbrechen“. Keine Behauptung, dass rohe IDs,
beliebige Warteschlangenreihenfolge oder sämtliche Sonderfälle
des Originalinterpreters damit abgedeckt sind.

Dieser Zweig berührt die laufende Abnahme der Raumobjekt-Bedingung
nicht; [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48375578772/artifacts/16322825104)
bestätigt: Die erste Aktion endet vor dem Fortsetzen, die zweite hat
begonnen und wird ohne Abschluss abgebrochen, der unabhängige Ablauf
endet weiterhin. Die normalen Studio-Aktionen sind noch nicht angebunden.

## Nachweis im regulären Studio

[Browser- und Laufzeitbeleg](https://github.com/nauen/adventure_studio/actions/runs/48380881856/artifacts/16324996320): Beide Schritte wurden im normalen Hintergrundeditor gespeichert und bei 430 px erneut geöffnet. Beide Exporte sind bytegleich. Unverändertes ScummVM bestätigt Abschluss vor Fortsetzung, Abbruch des zweiten Klicks, erfolgreiche erneute Eingabe sowie beide Stationsenden und den Kontrollspielstand.
