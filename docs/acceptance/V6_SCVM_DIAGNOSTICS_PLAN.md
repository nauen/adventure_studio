# Native Rätseldiagnose: Spielzustand an einem Autorenereignis erkennen

**Erster normaler Studio-Testweg in Station 7 nachgewiesen; der Leuchtturm-Fall unten bleibt als eigener Zeuge offen.**
Das ScummC-Werkzeug scvm ist ein eigener Prototyp, nicht der
unveränderte ScummVM-Spieltest des Studios. Der Quellstand bietet
Haltepunkte mit Raum/Skript/Position, Ausführung sowie lesbare Ansichten
für laufende Skripte, Spielwerte, Listen, Figuren, Kostüme, Objekte,
Räume und Verben. Die angekündigte Thread-Umschaltung und ein
Zurücksetzen der VM durch den interaktiven Run-Befehl stehen nur als
TODO im Quellcode. Die ursprünglichen Dateischlüssel- und Bootoptionen
separat von diesem sichtbaren Autorenablauf behandeln.

## Gezielte Abnahme

Im Leuchtturm den Zustand nach dem Einsetzen des vorhandenen Drahts
prüfen, ohne generierten Quellcode oder native IDs lesen zu müssen.
Die vorhandene benannte Interaktion reicht als Haltestelle. Die
Diagnose zeigt Raum, normal gewählte Bezeichnung des Objekts,
Rätselwert vor/nach der Aktion und den laufenden Ablauf. Andere
Interaktionen dürfen nicht versehentlich anhalten. Nach Fortsetzung
bleibt das Rätsel lösbar und derselbe exportierte Stand erreicht
beide bisherigen Endläufe. Wenn die Diagnose alternative Exportdaten
benötigt, diese separat kennzeichnen; die Produktabnahme gilt nur
dem unveränderten regulären SCUMM-Spielpaket.

Zuerst vorhandene Preview, Ausgabediagnose und Ressourceninspektion
wiederverwenden. Eine Vorschau oder ein gefundener Compilerfehler
allein belegt keine Laufzeitdiagnose. Kein neuer Interpreter, kein
Debugging als versteckter Ersatz für einen normalen Autorenweg und
kein Anspruch auf eine nicht implementierte Prototypfunktion.

[Erster Station-7-Test mit echtem Vorher-/Nachher-Wert](https://github.com/nauen/adventure_studio/actions/runs/48482527407/artifacts/16371232144).
