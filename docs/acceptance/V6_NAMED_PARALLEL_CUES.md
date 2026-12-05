# Station 7: Ein laufendes Warnsignal aus einem zweiten Ablauf beenden

**Abnahmeentwurf für S02, kein integrierter Funktionsnachweis.** Der
vorhandene Alarm startet bereits Ton und Figurenbewegungen ohne Warten;
das Statuspanel ist währenddessen bedienbar. Die vorhandene
Objektzeitfenster-Aktion ist sogar ein echtes lokales Script, aber mit
vorgegebenem Eingang, Zustand und Ablauf. Autoren können noch keinen
eigenen, benannten Hintergrundablauf aus vorhandenen Aktionen zusammenstellen,
von einer zweiten Interaktion stoppen und dessen Laufzustand prüfen.

## Konkreter Autorenablauf

Das vorhandene Station-Projekt öffnen. Im Service-Raum aus den normalen
Aktionsschritten den kurzen Hintergrundablauf **Warnsignal** anlegen:
einen vorhandenen Lichtzustand zusammen mit einem Ton setzen, warten,
danach automatisch beruhigen. Das vorhandene Alarmpanel startet ihn;
das Statuspanel darf unabhängig weiter den Alarm bestätigen und beendet
das laufende Warnsignal vorzeitig. Der native Stop muss zugleich den
bereits gestarteten Ton und den sichtbaren Warnzustand kontrolliert
ausräumen: Stoppen eines Scripts stoppt nicht automatisch seinen Ton.
Kein neues Skriptfeld, keine Opcode-Liste und keine zusätzliche Runtime.

## Abnahme vor Implementierung

- Beide Pfade im üblichen Editor speichern und erneut öffnen. Die gleiche
  benannte Routine muss bei Start, Abbruch und Zustandsbedingung
  referenziert bleiben. Umbenennen darf ihre Verweise nicht lösen;
  Löschen einer verwendeten Routine muss verständlich verhindert werden.
- Im exakt verlinkten ScummVM-Export das Statuspanel hit-testen, während
  Warnlicht und Ton schon aktiv sind. Nach frühem Abbruch sind beide
  aus und die alte verzögerte Abschlussaktion darf später nicht
  nachlaufen. Ein zweiter Abbruch bleibt ohne neuen Effekt.
- Ohne Abbruch erreicht der Ablauf selbst das notwendige Ende. Ein
  erneuter Start nach Ende setzt ihn neu in Gang. Schnelle Mehrfachstarts
  dürfen in diesem Autorenszenario nicht verdeckt mehrere Signalabläufe
  stapeln. Andere bewusst wiederbetretbare Script-Varianten bleiben im
  Abgleich offen, bis sie einen eigenen Autorenweg und Test haben.
- Den Service-Raum während der Wartezeit verlassen und zurückkehren.
  Der lokale Ablauf darf keine spätere Wirkung in einem anderen Raum
  verursachen. Die Projektentscheidung zur Wiederaufnahme nach
  Spielstand-Laden muss vor der Abnahme explizit geprüft werden.
  Die ursprünglichen Station-Spielenden müssen weiterhin erreichbar sein.

## Native Quelle und kleinster Ansatz

[ScummC v6](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h)
enthält den Script-Start (einschließlich Flags), Script-Stopp,
Laufabfrage und kooperatives Weitergeben getrennt. Das bestehende
[einfache Zeitfenster](../../src/adventure_studio/scumm_bootstrap.py)
benutzt bereits ein natives, raumlokales Script. Zuerst diesen
Exportpfad mit typisierten Studio-Schritten verallgemeinern, nicht
zusätzlich die gleichen Daten in der Timeline speichern. Für die
Laufabfrage den generierten Namen mit `isScriptRunning` verwenden
und im verlinkten Spiel belegen. [ScummVM 2.9.0](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L1499-L1515)
sucht damit globale **und lokale** Script-Slots. Das ähnlich benannte
`isRoomScriptRunning` prüft stattdessen den separaten Raumobjekt-Slot.
[stopScript](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L262-L291)
stoppt einen passenden globalen/lokalen Slot, bricht aber bei aktivem
Cutscene-Override im betreffenden Script ab. Der kleine Warnablauf
ist deshalb kein noch laufender, überspringbarer Evakuierungsfilm.
Die [Raumwechselbereinigung](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L1058-L1080)
tötet lokale Slots; sie belegt nicht automatisch das Ende bereits
erzeugter Ton- oder Sichtwirkungen. Diese Fälle im Spiel beobachten,
nicht aus dem Namen des Opcodes folgern.

Das [Prüforakel](../../tests/station_parallel_signal_oracle.py)
unterscheidet einen hör- und sichtbaren Start, normalen Abschluss und
echten frühen Stopp ohne verzögerte Folgewirkung. Seine fünf
Testfälle prüfen die Abnahmelogik; sie sind noch kein Stock-ScummVM-Lauf.
Globalausführungen, Freeze-Schutz und Wiederbetretbarkeit bleiben
eigene Fälle, keine pauschale S02-Abnahme.

### Konkrete Prüfpunkte für Raumwechsel und Spielstand

- Raumwechsel: Nach nachweisbar sichtbarem und hörbarem Start über
  die vorhandene Rücktür von Service nach Control gehen. Den Zielraum
  anhand der tatsächlich gerenderten Szene bestätigen, nicht aus der
  Klickposition ableiten. Ton im Zielraum weiter messen. Zurück in
  Service muss das Licht aus bleiben; über den ursprünglichen
  Ablaufzeitpunkt hinaus darf die Abschlussmeldung nicht erscheinen.
  `verify_room_departure` prüft diesen Beleg getrennt von Start/Stopp.
  Für den Export ist ein nativer Raum-Exit der kleinste Ansatz:
  [ScummC erkennt `local script exit()`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L1115-L1138);
  [ScummVM führt ihn vor dem Löschen der lokalen Slots aus](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/room.cpp#L75-L82).
  So kann das Statuspanel dieselbe sofortige Aufräumaktion auslösen wie
  die Rücktür, ohne dass unbeteiligte Töne pauschal beendet werden.
- Laden: Im laufenden Warnsignal über das native Menü speichern,
  normal beenden und den gespeicherten Stand in einem frisch gestarteten
  ScummVM laden. Script und Ton getrennt beobachten. Die native
  [Script-Slot-Serialisierung](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L1149-L1160)
  enthält Wartezeit und Position; der
  [Sound-Serializer](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/sound.cpp#L1468-L1471)
  enthält demgegenüber keinen PCM-Wiedergabefortschritt. Ein gespeicherter
  Script-Slot ist also kein Beleg für Tonfortsetzung. Der Export darf
  weder samplegenaue Fortsetzung versprechen noch einen hängenden
  Warnlichtzustand hinterlassen. Separat zeigen, dass der Statusschalter
  auch nach dem Laden beendet bzw. dass der natürliche Abschluss Licht
  und Ablauf zuverlässig bereinigt; die Sprach-/VOC-Kompatibilität
  bleibt im Abgleich gesondert sichtbar.
