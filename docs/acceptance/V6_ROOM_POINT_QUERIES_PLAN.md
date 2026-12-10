# Rätsel anhand von Raumpunkten und Laufbereichen

Die normale Raumbearbeitung zeigt bereits benannte Laufbereiche und ihre
Eigenschaften. Ein Rätsel kann zusätzlich einen festen Raumpunkt gegen
einen vorhandenen Bereich prüfen, den vom Interpreter gefundenen Bereich
lesen oder die **aktuell wirksamen** Eigenschaften eines Bereichs
speichern. Das ist nicht die Abfrage, welchem Bereich eine Figur gerade
zugeordnet ist. Die drei Abfragen gehören unter Interaktionen zu
Raumposition und Laufwegen, keine Expertenliste.

**Kleine vollständige Abnahme:** In einem vorhandenen Raum zwei
benannte Bereiche wählen. Einen Punkt innerhalb, an der Kante und
außerhalb gegen den markierten Bereich prüfen. Die Bereichssuche
zeigt bei Überlappung den nativen Vorrang und bei keinem Treffer
`-1`. Für Eigenschaften einen bereits sichtbaren Öffnungsmechanismus
verwenden: vorher und nachher denselben Bereich lesen, die Änderung
des Originalbits erkennen und ein unverändertes anderes Bit bestätigen.
Studioprojekt speichern, Desktop/Mobil erneut öffnen, den verlinkten
Export in unverändertem ScummVM beobachten und den bestehenden
Referenzablauf erhalten.

[ScummC-Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L860-L897)
und [ScummVM-Interpreter](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3311-L3316):
`isInBox` benutzt native Polygongeometrie, `getSpecialBox` scannt laut
[Implementierung](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/boxes.cpp#L501-L518)
rückwärts und bricht bei einem sichtbaren Player-only-Bereich vor der
Punktprüfung ab. Diese Sonderform nicht als „nächster Laufbereich“
anzeigen. [Eigenschaften](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3367-L3373)
werden bei gesetztem Spezialwert aus dem Extra-Feld gelesen.

## Präziser Zeuge für die erste gemeinsame Prüfung

Station 7, Raum Service: Die vorhandene Laufbox 1 reicht von
(8, 75) bis (311, 144). (30, 90) liegt darin, (8, 90) auf der
inkludierten linken Kante, (0, 90) liegt außerhalb. Der sichtbare
StatusPanel-Hinweis kann die Merker erst nach der Abfragekette zeigen:
Punktprüfung 1/1/0, Suche innen 1 und außen −1, Anfangsflags der Box 0.
Vor dem Start der Kette ist derselbe Hinweis absichtlich gesperrt.
Keine Figur in der Zeugenprüfung zu einer dieser Koordinaten versetzen.

Zum Vergleich die bisherigen Station-Enden und den Kontrollspielstand
am selben Export belegen. Die Prüfung eines dynamisch geöffneten
Rätselbereichs bleibt zusätzlich erforderlich, bevor „aktuell
wirksame Flags“ jenseits der statischen Standardbox als abgenommen gilt.

## Nachweis im regulären Studio

Station 7 zeigt die vorhandene Antwort erst, wenn der exportierte
Spielstand alle sechs Abfragen richtig auswertet. Box 1 ergibt am
inneren Punkt und auf der Kante 1, außen 0. Die Suche liefert innen 1
und außen −1, die Standardbox hat Flags 0.

Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48470102124/artifacts/16366191403) enthält das gespeicherte Projekt, die bytegleichen
Desktop-/Handy-Exporte und die Wiedergabe in unverändertem ScummVM.
Die beiden bisherigen Enden und der Kontrollspielstand bleiben erhalten.

Im exakt verlinkten Open-Ablauf sind alle sechs nativen Aufrufe mit
ihren Parametern vor den Zuweisungen vorhanden. Der Nullwert der
Eigenschaften ist ein erster Nachweis für die Standardbox, nicht für
eine Änderung der Flags während des Spiels.
