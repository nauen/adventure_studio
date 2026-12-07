# Station 7: Ein Hinweis aus mehr als zwei Voraussetzungen

Die Oberfläche zeigte zuvor höchstens zwei Bedingungsfelder. Dieses Limit
stammt aus dem Studiomodell, nicht aus booleschen Ausdrücken in ScummC.
Ein Autor soll eine dritte oder weitere Bedingung im normalen
Interaktionsablauf hinzufügen, ändern oder löschen können. Keine
Skripteingabe, kein Expertenmodus, kein vorab gewähltes Maximum.

## Probe am bestehenden Statusfeld

„Ansehen“ erhält zwei Varianten mit aktivem und quittiertem Alarm.
Solange die Schleuse geschlossen ist, erscheint der erste Hinweis. Nach
der regulären Reparatur, Öffnung und Rückkehr erscheint stattdessen der
zweite. Vor dem Alarm bleibt die ursprüngliche Beschreibung. Beide
bisherigen Endläufe, Rückwege und Kontrollspielstand bleiben erhalten.

Die normale Oberfläche zeigt die Reihenfolge der Bedingungen und „UND“
oder „ODER“ zwischen ihnen. Bei einer Mischung sind Klammern sichtbar
(die bisherige Teilbedingung wird jeweils zuerst ausgewertet). Einfacher
Altbestand und bereits gespeicherte Zweierbedingungen bleiben bytegleich
und dürfen sich nicht in ihrer Bedeutung ändern. Das Speichern und
erneute Öffnen muss alle Vergleichswerte derselben Variante wieder zeigen.

Zwei erlaubte Varianten, die erst durch die dritte Bedingung getrennt
sind, belegen die eigentliche Grenze. Ändert man dieselbe dritte Bedingung
so, dass beide Antworten möglich werden, weist die Überlappungsprüfung
die Änderung ab. Mehr als drei Zeilen sind zu prüfen, damit die
Lösung nicht nur eine weitere feste Spalte ergänzt. Diese Tests sind
Vorbereitung, keine Browser-/Spielabnahme.

## Vorbereitung

Der Modell- und Quelltest zeigt eine dritte Bedingung, die zwei ansonsten
identische Varianten trennt, und einen Ausdruck aus vier Vergleichen mit
sichtbarer Klammerung. Eine absichtlich überlappende dritte Bedingung wird
abgewiesen. Die zusätzliche Zeile ist optional; bestehende Projektdateien
werden nicht automatisch migriert. Der reguläre Zeileneditor verwendet dieselben Objekt- und
Variablenlisten wie die zweite Bedingung. Die Browserprobe ändert eine Zeile, ergänzt
und entfernt eine vierte und öffnet beide Varianten mobil. Der Browser- und der
Spielnachweis gelten für genau diesen exportierten Stand.

## Belegt: dritte Bedingung in beiden Varianten

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47755661703/artifacts/16032371244) hat im normalen Interaktionseditor beide Varianten
mit drei Bedingungen angelegt, die dritte bearbeitet, eine vierte
hinzugefügt und wieder entfernt. Beide gespeicherten Varianten wurden
bei 390 px über die normale Navigation geöffnet, geprüft und exportiert.
Die bestehende Story und alle bisherigen Interaktionsabläufe blieben
unverändert.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47762798070/artifacts/16035004170) spielte genau dieselben verlinkten
Ressourcen. Vor dem Alarm blieb die ursprüngliche Beschreibung
(5032 gemessene Schriftpixel). Nach der Quittierung erschien bei
geschlossener Schleuse „HATCH STILL CLOSED“ (2336). Nach tatsächlicher
Öffnung und Rückkehr in den Technikgang erschien „HATCH IS OPEN“
(1708). Der Test schließt Bewegung der Figuren als Schrift aus
und prüft, dass die Meldung wieder verschwindet. Beide bisherigen
Endläufe und der unveränderte native Kontrollspielstand bestanden.

Der Nachweis schließt die feste Zweiergrenze für diese Vergleiche,
nicht die vollständige ScummC-v6-Abdeckung. Zusätzliche Zeilen
vergleichen aktuell Objektzustände oder Spielvariablen; frei
verschachtelte Ausdrücke, weitere native Prüfungen in jeder Zeile und
andere Skriptkontexte sind nicht durch diesen Ablauf belegt.
