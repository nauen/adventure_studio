# Eine gemeinsame Reaktion auf nicht belegte Objektaktionen

**Stand: Quell- und Ablaufvertrag, noch keine Studio-Abnahme.**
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
