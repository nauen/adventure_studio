# Klassische Animationsnummern beim COST-Import erhalten

Der aktuelle Übernahmeweg lehnt eine Standarddatei ab, wenn ihre
Animationsgruppe nicht durch vier teilbar ist. Das ist keine Quellgrenze:
[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/cost_parse.y#L181-L204)
verwendet 1–5 für die Standardnamen, darunter Laufgruppe 2. Gruppe,
Richtung und Skriptoperand müssen getrennt bleiben. Eine explizite
Richtung hat den Ressourcenslot Gruppe × 4 + Richtung;
[der Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/cost_parse.y#L471-L483)
weist Gruppen ab 63 ab. Dagegen sind die Werte ab 244 im existierenden
Skriptpfad besondere Figurenbefehle, keine zugewiesenen COST-Gruppen.

Das getrennte Diagnose-Skript erzeugt mit dem gepinnten `cost` aus
einer kleinen Richtungsanimation die Gruppe 2, liest den echten Slot 10
und protokolliert die aktuelle Ablehnung. Vor einem Eingriff am gemeinsamen
Modell erst diesen fachlichen Fehler nachweisen und die Stellen prüfen,
die heute denselben Wert auch beim Skriptaufruf verwenden. Der normale
Kostümeditor soll native Nummern bewahren. Bereits gespeicherte Projekte
und eigene Figurenzuordnungen nicht umnummerieren oder Gegenstücke allein
aus einem nicht gespeicherten Namen erraten.

Prüfung: Standardgruppe 2 und unabhängige Zusatzgruppe (z. B. 11) ungleich
der üblichen Studio-Abstände erhalten; nur eine Richtung ändern. Beim
Speichern, mobilen Wiederöffnen und erneuten Kompilieren müssen beide
Gruppen ihre Slots behalten. Stock ScummVM muss im regulären Spiel die
tatsächlich ausgewählte Figur in der geänderten Richtung zeigen. Das
bereits abgenommene Station-7-Archiv mit Gruppe 8 darf sich nicht ändern.
Sonderbefehle und die Darstellung von West-Spiegelung bleiben separat.

Status: Quellenprüfung und ausführbarer Testentwurf; kein nativer
Lauf dieses neuen Tests und keine Änderung am Produkt in diesem Branch.
