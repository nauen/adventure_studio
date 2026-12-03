# Offener Integrationsvertrag für eine eigene v6-Spielschrift

Die Auswahl enthält die originalen CHAR-Bytes, einen SHA-256 und die
explizite nicht-ASCII-Zuordnung. Kein Pfad auf dem Autorenrechner und keine
Annahme über den Inhalt des Slots 0x80. Vor dem Linken müssen die
tatsächlich verwendeten Bytepositionen des erzeugten Story- und VOC-Plans
und die festen ASCII-Slots in der unveränderten Schrift vorhanden sein.

Die ScummC-Toolchain generiert bei Stimmen mit erweiterten Zeichen einen
gemeinsamen Zeichensatz. Eine optionale Benutzerschrift muss nach der
Bestimmung dieses gemeinsamen Plans und vor dem Linken gelten; sie
darf nicht still von der automatischen Stimme-/Sprachschrift überschrieben
werden. Ohne Auswahl läuft der bestehende Export unverändert. Ist nach
einer Textänderung die Zuordnung nicht mehr vollständig, zeigt Studio
die betroffenen Slots, statt einen sichtbaren falschen Buchstaben zu erzeugen.

Abnahme bleibt offen: Zuweisung über Studio, Speichern und erneutes
Öffnen, exact gleiche CHAR-Bytes im Leuchtturm-Export, Unterscheidung
eines sichtbaren Buchstabens und unveränderte VOC-Wiedergabe sowie
beide vorhandenen Enden im unveränderten ScummVM.
