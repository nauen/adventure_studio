# ScummC- und ScummVM-Testdiagnose im normalen Autorenfluss

Phase 2, Diagnoseabgleich. `scvm` ist der alte ScummC-Interpreter mit
eigenem Debugger. Er darf nicht mit dem für Spiele bereitzustellenden
unveränderten ScummVM verwechselt werden. Kein neuer Interpreter als
Voraussetzung für fertige Spiele und kein Expertenmodus im Studio.

## Was tatsächlich nachgewiesen ist

- [Gepinnter `scvm`-Debugger](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scvm_dbg.c#L596-L664)
  bietet u. a. Laufsteuerung, Pause an Raum/Skript/Adresse sowie Ansichten
  zu Spielzustand, aktiven Abläufen, Figuren, Räumen, Objekten, Verben und
  Werten. Einige Befehle deklarieren nur eine Oberfläche: etwa die
  Auswahlangabe im `thread`-Befehl wird im Quellcode noch nicht umgesetzt.
- [Realer Legacy-Lauf](https://github.com/nauen/adventure_studio/actions/runs/47977686597/artifacts/16130757618):
  Die bytegleichen Professor- und Station-7-Exporte aus dem Studio lassen
  sich im Legacy-Debugger öffnen, Skript 1 hält an Adresse 0. Beide
  Protokolle enthalten `AT_BREAKPOINT`, den echten Codezeiger und
  Diagnosedaten zur Figur und zum laufenden Ablauf. Keine Dateiveränderung.
- [Gezielter Wiederaufnahmeversuch](https://github.com/nauen/adventure_studio/actions/runs/47978038333/artifacts/16130099064):
  Beide Skripte wurden nach der ersten Pause tatsächlich weiter ausgeführt.
  Die zweite angemeldete Haltadresse 6 wurde im Versuch nicht getroffen.
  Professor endete im alten Interpreter mit einem Array-Grenzfehler
  (Skript 1); Station 7 mit einer nicht unterstützten oder ungültigen
  Operation (Skript 11). Dieselben Pakete hatten ihre Referenzabnahmen
  in Stock ScummVM bestanden. Das begrenzt den Legacy-Debugger als
  durchgängige Backend-Lösung; weder allgemeine Legacy-Inkompatibilität
  noch ein entsprechender Spielfehler in ScummVM ist damit bewiesen.

## Produktfolge

Die normale Testansicht soll die zur Autorenfrage passenden
Informationen anbieten, nicht das Kommandozeilenmenü abschreiben.
**Testmarke protokollieren** ist der Weg, um festzustellen, ob eine
bestimmte Aktion in der echten Zielruntime erreicht wurde. Ihre
[Abnahme](V6_STATION_DEBUG_CHECKPOINT.md) ist getrennt von Anhalten,
Weiterlaufen und dem Lesen von Spielwerten oder aktiven Abläufen.
Die Auswertung von Testprotokollen und native Haltepunkte sind erst
belegt, wenn sie über den vorgesehenen Studio-Weg erreichbar sind.
