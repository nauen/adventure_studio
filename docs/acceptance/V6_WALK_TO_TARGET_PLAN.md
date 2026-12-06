# Station 7: Eine Figur zu einem anderen Spielobjekt schicken

**Vorbereitung; nicht implementiert oder abgenommen.** Eine Figur soll in
einer Szene einer anderen Figur folgen oder zu einem benannten Raumobjekt
gehen können, ohne dass der Autor dessen X/Y-Position doppelt pflegt. Das
gehört zur bestehenden Aktion „Figur laufen lassen“ im normalen Editor.

## Kleinster sichtbarer Autorenablauf

1. Station 7 im Studio öffnen. Im Servicebereich eine neue
   LookAt-Variante am Statuspanel anlegen. Die Technikerin soll zum
   Wartungsroboter laufen. „Abstand automatisch“ ist die Engine-Vorgabe;
   optional kann der Autor einen expliziten horizontalen Abstand wählen.
2. Dieselbe Technikerin in einer unabhängigen LookAt-Variante zu einem
   vorhandenen Raumobjekt schicken. Hier braucht es keinen Abstand,
   weil das Objekt bereits seine native Anlaufposition und Drehung hat.
   Wie bisher kann man danach „Auf Figur warten“ hinzufügen.
3. Speichern und mobil sowie am Desktop wieder öffnen. Figur und Ziel
   werden namentlich zurückgelesen; die normale Koordinaten-Variante
   bleibt unverändert. Beide Interaktionen regulär exportieren.
4. In genau demselben, unveränderten ScummVM-Export beide Wege prüfen.
   Den Roboter mit einer vorhandenen Koordinaten-Aktion vor der zweiten
   Probe an eine andere Position stellen; die Technikerin muss auch dort
   den autorierten Abstand erreichen. Beim Objekt steht sie am nativen
   Anlaufpunkt und blickt in die dafür vorgesehene Richtung. Das
   bisherige Station-7-Spiel einschließlich beider Endläufe bleibt
   unverändert. Einen Zustand außerhalb des gemeinsamen Raums gesondert
   testen; kein erklärungsloser Raumwechsel.

## Nachweis vor Integration

- [ScummC, Opcode 0x7d](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L240-L245)
  nimmt drei Argumente an. Nicht durch statisch kopierte Koordinaten
  ersetzen. Die vorhandene Koordinaten-Aktion benutzt weiterhin 0x7e.
- [Stock ScummVM, Objekte und Figuren](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1300-L1338)
  nutzt für Raum-/Floating-Objekte deren native Anlaufposition und
  Richtung. Der Abstand wird nur für ein Figurenziel ausgewertet;
  Null bedeutet dort den aus Skalierung und Zielbreite ermittelten
  Standardabstand. Bei mehreren Räumen bestimmt der native
  Raumzustand die Gültigkeit. Keine neue „Distanz“-Option für Objekte.
- Der kleine Modelltest trennt Position, Objekt und Figur, prüft
  Bezeichner und behält die bestehenden Koordinaten-JSONs und Exporte
  unverändert. Ein getrennter Beleg für Raumobjekte und Figuren ist
  nötig, bevor beide Varianten im Abgleich „Abgenommen“ heißen.
