# Station 7: Ein Hinweis aus mehr als zwei Voraussetzungen

Heute zeigt die Oberfläche genau zwei Bedingungsfelder. Dieses Limit
stammt aus dem Studiomodell, nicht aus booleschen Ausdrücken in ScummC.
Ein Autor soll eine dritte oder weitere Bedingung im normalen
Interaktionsablauf hinzufügen, ändern oder löschen können. Keine
Skripteingabe, kein Expertenmodus, kein vorab gewähltes Maximum.

## Probe am bestehenden Statusfeld

Für „Ansehen“ soll der Hinweis auf die geöffnete Schleuse nur erscheinen,
wenn der Alarm aktiv und quittiert ist und der Spieler zuvor tatsächlich die
Schleuse geöffnet hat. Den Ansehen-Hinweis vor dem Alarm, nach dem Alarm
ohne Quittierung und nach Quittierung ohne geöffneten Zugang prüfen.
Nachdem der Spieler die Schleuse geöffnet hat und zurückgekehrt ist, muss
er den neuen Hinweis am selben Statusfeld sehen. Beide bisherigen
Endläufe, Rückwege und Kontrollspielstand bleiben erhalten.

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
werden nicht automatisch migriert. Der reguläre Zeileneditor und die
Browser-/ScummVM-Abnahmen stehen noch aus.
