# Native Laufzeitbedingungen in Station 7

Im Interaktionseditor kann die erste Bedingung den nativen Status eines
Soundeffekts des Interaktionsraums prüfen: **0 = aus**, **1 = aktiv**.
Die Abfrage liest `isSoundRunning` direkt im Spiel. Sie verlangt keine
Spiegelvariable und führt keinen frei eingegebenen Quelltext aus.
Eine vorhandene Objekt- oder Variablenbedingung kann über UND/ODER
hinzukommen. Mögliche Mehrdeutigkeit mehrerer Varianten wird abgewiesen.

Der native Status umfasst auch einen vom Interpreter eingereihten Start.
„Aktiv“ ist deshalb nicht immer gleichbedeutend mit „gerade hörbar“.
Die Spielabnahme beobachtet beides getrennt.

## Abnahme

1. Im unveränderten Station-Projekt im Raum Airlock für WindowPanel / Pull
   den bereits vorhandenen Sound EvacuationSignal starten.
2. HatchPanel / Pull mit zwei Soundstatus-Varianten anlegen. Den bisherigen
   Objektzustand vor dem Start, den aktiven Zustand während des Tons und
   den ursprünglichen Zustand nach dem Ton beobachten.
3. Das Projekt regulär speichern, frisch öffnen und exakt so als Spiel
   ausgeben. Beide alten Endläufe und ihre Push-Verben bewahren.

[Quellversuch in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47290224797/artifacts/15819098646):
Vor, während und nach dem Ton reagierte das Fenster sichtbar
unterschiedlich; beide bisherigen Endläufe blieben intakt. Das belegt
das native Verhalten, **noch nicht** die reguläre Studio-Abnahme.

Weitere native Abfragen, einschließlich Actor-Aufenthalt und Musikstatus,
bleiben getrennt nachzuweisen. Die Abdeckung dieses Autorenlaufs ist kein
Abschluss des ScummC-v6-Umfangs.
