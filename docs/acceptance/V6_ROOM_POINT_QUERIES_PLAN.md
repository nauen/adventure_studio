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
