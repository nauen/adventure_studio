# Figurenverhalten: Einen Ablauf beim Laufen auslösen

Im normalen Figurenformular einen vorhandenen spielweiten Hintergrundablauf
als **Ablauf beim Laufen** auswählen, speichern oder entfernen. Die bestehende
[Sprechbindung](V6_ACTOR_SPEECH_BEHAVIOR.md) ist davon unabhängig.
Keine Skriptnummern und kein weiterer Editor. Raumlokale Abläufe sind als
Figurenbindung nicht verfügbar: Eine Figur kann den Raum wechseln und eine
lokale Skriptnummer könnte dann einen anderen Ablauf bezeichnen.

[ScummC setzt eine native Laufbindung](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L505-L528).
[ScummVM ruft sie statt der normalen Laufanimation auf](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L919-L942).
Der Adapter übernimmt deshalb zuerst die klassischen vier Richtungen mit
den sofortigen Richtungs-Chores 248–251 (nicht mit einem Drehbefehl, der
das Bewegungsbitfeld ersetzen würde). Er spielt über die
[native Umleitung 57](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.h#L30-L36)
das aktuell gewählte Laufbild ab, dann startet er den vorhandenen Ablauf.
Eine Richtungsänderung beim Laufen kann erneut auslösen. Das normale Ende
in v6 nutzt direkt das Standbild; die Einstellung bedeutet nicht „bei Ankunft“.
Ohne Bindung bleibt die native Standardbehandlung erhalten.

## Kleine Abnahme in Station 7

1. Einen benannten spielweiten Ablauf auswählen, der einen Spielwert setzt.
   Bei der Technikerin speichern, bei 430 px laden und bytegleich exportieren.
   Sprechbindung und vorhandene Station-Aktionen bleiben erhalten.
2. In unverändertem ScummVM vor dem Lauf keinen Spielwertwechsel messen.
   Über einen freien Interaktionsplatz einen Lauf mit Richtungswechsel
   starten und Figur in Bewegung, Spielwert und Ruhebild am Ziel prüfen.
3. Raum verlassen und bei Rückkehr in Gegenrichtung erneut prüfen.
   „Kein Ablauf“ speichern und erneut exportieren: dieselben Wege und
   Laufbilder, aber kein neuer Spielwert. Beide Referenz-Enden unberührt.
