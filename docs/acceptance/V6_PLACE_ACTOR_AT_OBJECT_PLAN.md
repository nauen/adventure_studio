# Phase 2: Eine Figur an einem benannten Raumpunkt ins Bild setzen

**Vorbereitung.** Im normalen Bewegungswerkzeug bedeutet „An einem
Raumobjekt platzieren“: die Figur am aktuell gültigen Anlaufpunkt des Objekts
einsetzen, nicht hinlaufen und keine festen X/Y in den Ablauf kopieren.
Ein eigener Lauf- und Warte-Schritt bleibt für sichtbare Wege verfügbar.

## Abnahme an Station 7

1. Im vorhandenen Projekt einen kleinen Auftritt am benannten Zugang
   authorieren und mobil wie am Desktop erneut öffnen. Die Figur tritt am
   Anlaufpunkt ins Bild. Keine bearbeitete Spiel-ZIP oder SCUMM-Konsole.
2. Dieselbe Platzierung auslösen, nachdem ein bewegliches Ziel an einer
   eindeutig anderen Position verschoben wurde. Native Beobachtung der
   tatsächlichen Fußposition, nicht nur der erzeugten Quellzeile.
3. Ein zuvor im Raum vorhandenes Testobjekt aufnehmen. Eine darauf
   zielende Platzierung darf weder auf den Inventarträger noch auf eine
   ungefragte Ersatzposition springen; der anschließende Ablauf bleibt frei.
4. Eine Figur, die am Anfang in einem anderen Raum steht, zur sichtbaren
   Szene holen. Normale und frühe Escape-Ausführung müssen dieselben
   erforderlichen Endpositionen und den nächsten Interaktionszustand
   erreichen. Beide bisherigen Endläufe und Laden bleiben grün.

## Native Grenze und kleinster Lösungsweg

[ScummC v6](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L970-L976)
nimmt bei `putActorAtObject` drei Operanden. Bei
[Stock ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/script_v6.cpp#L1400-L1416)
lädt `0xFF` keinen neuen Zielraum, sondern behält den Actor-Raum.
Fehlt das Objekt, benutzt die VM ohne weitere Prüfung (160,120). Für einen
Auftritt in der laufenden Szene soll der Editor daher den geladenen Raum
als Ziel verwenden und das tatsächliche vorhandene Raumobjekt vor dem
Einsatz prüfen. `whereIsObject` unterscheidet
[Raum, Inventar und fehlende Instanz](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/object.cpp#L344-L373).
Ein nicht geladener Zielraum ist ein eigener, ungeprüfter Pfad, keine
Begründung für eine stillschweigende Ersatzposition.

Das bestehende Bewegungsmodell und die Escape-Reihenfolge für dynamische
Ziele wiederverwenden. Einen neuen Schnappschuss- oder Kamera-Mechanismus
nur einführen, wenn die vorhandenen Verträge den Ablauf nicht abbilden.
