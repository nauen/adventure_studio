# Eine gemeinsame Reaktion auf nicht belegte Objektaktionen

**Stand: nativer Quellversuch abgenommen, kein Studio-Autorenweg.**
Ein Autor soll an einem normalen Raumobjekt auswählbare Aktionen wie
„Öffnen“ einzeln behandeln können und eine Reaktion für andere tatsächlich
ausgelöste Aktionen hinterlegen. Dafür nicht jede Aktion duplizieren
oder einen Compiler-Befehl eintippen. Gesperrte Aktionen bleiben gesperrt.

## Quellenvertrag

- [ScummC verbentry](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L967-L984)
  kennt explizite Verben und genau einen `default:`-Zweig. Die
  Syntax gilt für Objektverben, nicht für das Spielmenü.
- [ScummVM v6 getVerbEntrypoint](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L242-L258)
  sucht die VERB-Einträge von vorn und hält bei der konkreten Aktion
  oder bei FF. Der Ersatz-Eintrag muss hinter allen konkreten Verben
  stehen. Nur im Quelltext „zuletzt“ ist noch kein Beleg für die
  Reihenfolge in der kompilierten VERB-Tabelle.
- Der normale Studio-Export ergänzt gegenwärtig `case {Verb}:` in
  vorhandenen Objektblöcken. Eine sichtbare Ersatzreaktion ist weder
  ein neues sichtbares Spielverb noch das „Sonst“ einer einzelnen
  bestehenden Bedingung. Sie darf insbesondere nicht versehentlich als
  Auffangziel bei der Abfrage nach `PickUp` oder `WalkTo` dienen.
  Diese Abfragen betreffen auch die bestehende Steuerung und müssen
  in der nativen Integration geprüft werden.

## Kleine sichtbare Abnahme

Im üblichen Interaktionseditor an einer Station-7-Anzeige eine
spezifische Aktion und eine Ersatzreaktion mit verschiedenen sichtbaren
Meldungen speichern. Am Desktop und bei 430 px wieder öffnen und
bytegleich exportieren. In unverändertem ScummVM drei Pfade vergleichen:
konkrete Aktion, eine sonst nicht belegte auswählbare Aktion und einen
normalen Laufklick. Eine danebenliegende Tür, ein anderer Hotspot und
die Inventaraufnahme behalten ihr bisheriges Verhalten. Den VERB-Block
des exakt geprüften Exports mit der tatsächlichen Aktionsauswahl
abgleichen. Nicht still einen nativen Ersatzpfad hinzuschalten, falls er
nötige Lauf-/Aufnahmeabfragen abfängt.

Ein früher Quellprobe eignet sich als Negativkontrolle: Ein absichtlich
zuerst stehender Ersatzpunkt darf nicht als funktionierende reale
Implementierung gelten. Vor einer Studioänderung nur die engste
Original-Engine-Semantik nachweisen, keine neue Bedienoberfläche neben
dem vorhandenen Interaktionseditor.


## Gesicherter Quellversuch

[Unverändertes ScummVM auf dem gezielt kompilierten Versuch](https://github.com/nauen/adventure_studio/actions/runs/48896280059/artifacts/16580930415):
Die native Tabelle der Anzeige enthält die konkreten Eingänge 7, 6 und 5
vor FF. „Ansehen“ protokolliert nur den konkreten Zweig, „Öffnen“
ohne eigenen Eingang danach nur die Ersatzreaktion. Das ist noch
kein Nachweis für Bedienbarkeit in Studio oder Inventar und Laufwege.

**Grund für die nächste Negativprüfung:** Der [Standard-Satzablauf für
Use/Give](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L504-L510)
fragt den internen Eingang Preposition ab und übergibt den ursprünglichen
Befehl als Argument. Ein bloßer Filter „nur sichtbare Aktionen“ im
FF-Zweig unterscheidet den internen Preposition-Aufruf daher nicht vom
echten Use. Entsprechendes gilt für die [interne SetBoxes-Abfrage bei
Öffnen/Schließen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L457-L479).
Vor einer Studio-Freigabe eine getrennte Vergleichsprobe mit
Inventar-Use und einer Tür ausführen. Wenn FF die internen Eingänge
verändert, die Ersatzmeldung an der bestehenden tatsächlichen
Satzentscheidung abbilden, nicht die Inventar-/Türlogik umschreiben
oder mit einem wirkungslosen Zeilenfilter absichern.
