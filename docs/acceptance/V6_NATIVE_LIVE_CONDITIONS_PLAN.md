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

[Reguläre Studio-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/47294978512/artifacts/15822600191): Beide Varianten wurden im Editor angelegt und gespeichert. Ein frischer Chrome-Tab öffnete genau diese Datei und exportierte das Spiel. Stock ScummVM zeigte 784 → 1024 → 784 Marker-Pixel und zeichnete den laufenden Ton auf. Beide bisherigen Endläufe beendeten das Spiel mit Exit 0.

## Figurenanwesenheit

Als erste Bedingung lässt sich auch der **native Actor-Aufenthalt** wählen.
**0** bedeutet „nicht im aktuellen Raum“, **1** „im aktuellen Raum“. Alle
Figuren des Projekts sind auswählbar, auch wenn sie in einem anderen Raum
starten. Der Export vergleicht den mit getActorRoom ermittelten Raum der
Figur mit dem aktuellen Raum. Eine zusätzliche Spielvariable ist nicht nötig.

[Reguläre Studio-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/47305212795/artifacts/15827440169): Die positive
Regel im Service-Raum und die negative in der Luftschleuse prüfen dieselbe
Figur. Das exakte, erneut geöffnete und exportierte Spiel bewahrt die
Soundstatus-Varianten und erreicht beide bisherigen Enden.

Weitere native Abfragen und die Verwendung beliebiger Raum-IDs sind offen.

## Zugewiesene Laufbox

„Nativer Actor auf Laufbox“ prüft die vom Interpreter zugewiesene Box im
Interaktionsraum: **1** trifft nur für diese Box in diesem Raum zu, **0**
auch für eine Figur in einer anderen Box oder außerhalb des Raums.
Die Abfrage verwendet keine Spiegelvariable und ist kein Geometrietest.
Bei der Bearbeitung verschiebt der Editor betroffene Boxreferenzen oder
weist eine Löschung zurück, wenn sie die Bedingung ungültig machen würde.

[Reguläre Studio-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/47315222918/artifacts/15831971024): Im bestehenden Service-Raum zwei
verbundene Boxen erstellt und zwei Varianten am Statusfeld gespeichert.
Ein frischer Chrome-Tab öffnete genau die gespeicherte Datei und
exportierte das Spiel. Im unveränderten ScummVM wechselt der Roboter
beim ursprünglichen Alarm von rechts nach links. Dieselbe Interaktion
schaltet jetzt entgegengesetzt; die Kontrollfälle für Sound und
Figurenanwesenheit sowie beide alten Endläufe bestanden.

Die **geometrische** Abfrage bleibt ein eigener Autorenpfad. Die
[Compilerprobe](https://github.com/nauen/adventure_studio/actions/runs/47314623251/artifacts/15829298944) und der
[Spielversuch](https://github.com/nauen/adventure_studio/actions/runs/47312459429/artifacts/15830410510) belegen nur den korrigierten
Quellpfad und den unveränderten Interpreter, noch nicht das Studio.
