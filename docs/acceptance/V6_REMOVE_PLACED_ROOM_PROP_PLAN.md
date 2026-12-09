# Eine eingesetzte Requisite wieder aus dem Raum entfernen

Eine bereits platzierte Requisite aus einem anderen Raum soll mitten im Spiel
wieder verschwinden und ihren Platz für eine erneute Platzierung freigeben.
Sie soll dann weder gezeichnet noch anklickbar sein. Das Original im
Ursprungsraum behält Bild, Zustand, Regeln und Aufstellort. „Objektzustand
auf 0“ ist keine Lösung: Dieser Zustand hängt an der gemeinsamen SCUMM-ID.

- Vorhandene [Platzierung und Objektwahl](V6_REUSABLE_ROOM_PROP_PLAN.md)
  sowie [Erkennung geladener Objekte](V6_LIVE_ROOM_OBJECT_MEMBERSHIP_PLAN.md)
  wiederverwenden. Eine lokale Requisite ist kein entfernbares Fremdobjekt.
- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L998-L1003)
  schreibt drei Werte zu Kernelbefehl 104. [Unverändertes ScummVM v2.8](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3007-L3012)
  verwendet den zweiten und dritten Wert als Grenzen; für eine ausgewählte
  Requisite sind beide die gleiche aufgelöste ID. Der erste Wert wird
  ignoriert. Keine numerischen Bereichsgrenzen vom Autor verlangen.
- [Der Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/object.cpp#L1735-L1747)
  löscht den lokalen Floating-Eintrag, ändert aber den gemeinsamen Objektzustand
  nicht und markiert die frühere Zeichenfläche nicht. Daher sind ein echter
  sichtbarer Bildwechsel im selben Raum und wieder freies Klickziel Pflicht.
  Ersetze den gemeinsamen Objektzustand nicht durch 0. Vor Integrationen
  nachweisen, dass eine gezielte native Neuzeichnung ohne stehenbleibende
  Pixel funktioniert und keine alte Zeichnungsreferenz erhalten bleibt.
  Kandidat: [den aktuellen Zustand erneut setzen](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1213-L1221)
  markiert die noch auffindbare Fläche und leert die alte Zeichnungsqueue,
  ohne einen anderen Zustand in die gemeinsame ID zu schreiben. Danach
  erst den Floating-Eintrag freigeben. Dies ist eine Quellfolgerung,
  noch kein Nachweis des sichtbaren Ergebnisses.
- Eine gerade laufende Aktion der entfernten Requisite darf nicht durch
  einen freigegebenen Codepuffer weiterlaufen; vorhandene Objektaktions-
  und Stopplogik prüfen. Ein erneuter Entfernungsaufruf ohne geladenen
  Eintrag ist ein folgenloser Vorgang.

## Abnahme in Station 7

Anderweitig identischen regulären Export des Technikgangs verwenden.
Prüflampe am vorhandenen Statuspult einsetzen, prüfen und entfernen;
prüfen, dass dieselbe Stelle wirklich leer und das Objekt nicht geladen
ist, bevor die Requisite wieder hingestellt wird. Zweite vorhandene
Requisite bleibt unberührt. Danach Ursprungslampe im Kontrollraum und
beide Spielenden samt Kontrollspielstand prüfen. Am Desktop speichern,
bei 430 px wieder öffnen und denselben nativen Export benutzen. Kein
Quellprojekt nachbearbeiten. Der neue Test beschreibt die kleinste
Autorenfunktion, nicht deren fertige Implementierung.

## Nachweis im regulären Studio

[Browser- und Laufzeitbeleg](https://github.com/nauen/adventure_studio/actions/runs/48395815154/artifacts/16331287084): Im normalen Interaktionseditor gespeichert und bei 430 px wieder geöffnet. Beide Exporte sind bytegleich. Unverändertes ScummVM zeigt die echte Freigabe im laufenden Raum, erneutes Platzieren, das Original am Ursprungsort und beide Station-7-Enden samt Kontrollspielstand.
