# V6-Autorenpfad: Lauftempo und Kostümrhythmus einer Figur

Die folgende Abnahme belegt einen konkreten Studio-Pfad, nicht den gesamten
nativen Wertebereich. Ziel ist eine
sichtbare Regieentscheidung: dieselbe Figur läuft die gleiche Strecke
unterschiedlich schnell und kann ihre Schrittanimation unabhängig davon
langsamer oder schneller abspielen. Die unveränderte Evakuierung bleibt
Regressionsfall und Ausgangspunkt für die spätere Timeline (ST06).

## Unverändertes Ausgangsprojekt

[Station 7 mit abgenommener Evakuierung](https://github.com/nauen/adventure_studio/actions/runs/46970766153/artifacts/15656745101)
ist der Ausgangspunkt, nicht ein neues Testspiel. Der reguläre
`examples/build_station.py` liefert die kanonische Editor-Datei mit
SHA-256 `ec2a4fc58c0f6060767ab9d50bbe36940818000611a1db201fcbb8baf85b999c`
(zuletzt bytegenau im
[Station-Kostümtest](https://github.com/nauen/adventure_studio/actions/runs/47266273158/artifacts/15809497978)
gegen das abgenommene Ausgangsprojekt vor jeder Änderung geprüft).

In Airlock trägt `SpeakerPilot` bei (104,132) *Pose0* und *Stride*
als zwei tatsächlich verschiedene, wiederholte Frames der vorhandenen
Laufanimation in allen vier Richtungen. Der Originalablauf
`Airlock / EvacuationPanel / Push` belegt dieselbe Figur auf einer
Strecke bis X504 und zurück; `LaunchPanel / Push` schließt weiterhin
das ursprüngliche Spiel ab. Die Regieprobe gehört ausschließlich in
den bislang freien `Airlock / EvacuationPanel / Pull`. Keine Änderung
an den Push-Verben, Sound, Kamera oder Spielzuständen der Evakuierung.

## Abnahme vor dem Merge

1. Im Studio dieselbe Figur zwischen X104 und X216 bei Y132 laufen
   lassen. Ein Durchgang mit langsamem und ein Durchgang mit schnellerem
   X-Tempo; die Y-Vorgabe bleibt gleich. Start, Weg, Ankunft und
   Rückkehr bleiben identisch. Keine Kamerafahrt im Messintervall.
2. In einem getrennten Messintervall bei konstantem Lauftempo die
   Wiederholung der Kostümframes verändern. Am gleichen Spielerexport
   echte Zeitpunkte bzw. Framewechsel an einem figurrelativen
   Fußausschnitt messen, nicht nur einen anderen SCC-Parameter lesen.
   Dauer, Framewechsel und Wegstrecke getrennt berichten.
3. Anfängerfreundlich beide Größen eigenständig beschriften:
   Bewegungsdistanz je Schritt gegenüber Ticks je Kostümframe.
   Kleinere Frame-Zahl ist schneller. Den beabsichtigten Endzustand
   explizit setzen und nach Escape prüfen; wenn ein Testlauf abbricht,
   darf er kein neues rätselrelevantes Ereignis auslösen.
4. Über den regulären Studio-Speichern/Wiederöffnen/Export-Workflow
   authorieren, die tatsächlich exportierten beiden native Dateien
   bytegenau im unveränderten ScummVM spielen. Vorhandene Szene,
   eigener Pull-Test und beide ursprünglichen Endläufe bleiben separat
   erkennbar. Das visuelle Testmanöver verändert keine Inventar- oder
   Alarmbedingung.

## Native Grenzen dokumentieren, keine Werte erfinden

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L418-L422)
  exportiert `setActorWalkSpeed(x,y)` als getrennte Achsen. In
  [ScummVM v2.8](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/actor.cpp#L473-L486)
  wird ein bereits in Bewegung befindlicher v6-Actor sofort neu berechnet.
  Die [Festkomma-Rechnung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/actor.cpp#L497-L538)
  legt nahe, Extremwerte und Null getrennt zu prüfen. Aus den zwei
  Testgeschwindigkeiten keine allgemeine Writer-Grenze ableiten.
- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L478-L481)
  besitzt separat `setActorAnimSpeed(ticks)`. Der
  [native Setter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/actor.h#L282-L289)
  speichert ein Byte und setzt den Fortschritt zurück. Der
  [Vergleich nach dem Hochzählen](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/actor.cpp#L2718-L2723)
  bedeutet: 0 hält die Animation nicht an. Es gibt keinen
  Sonderwert „ursprüngliches Tempo wiederherstellen“.
  Die isolierten Vorlauftests sichern diese Operanden ohne Eingriff
  in den laufenden Leuchtturm-Akzeptanzbranch.

Der [ursprüngliche native Export](https://github.com/nauen/adventure_studio/actions/runs/46970766153/artifacts/15656745101)
enthält genau dieselbe Studio-Datei (SHA-256 oben). Im vorhandenen
ScummVM-Bildlauf wurden schon 25 *Pose0*- und 10 *Stride*-Aufnahmen
in Bewegung anhand der unterschiedlich hohen Stiefel unterschieden.
Zwei teilweise verdeckte Aufnahmen wurden bewusst nicht klassifiziert.
Der Bildhelfer behält diesen dritten Zustand bei und ist mit
verschobenen und verdeckten Testfällen abgesichert. Das ist eine
Baseline, noch kein Nachweis einer geänderten Schrittgeschwindigkeit.

## Konkretes Studio-Szenario

„Actor Lauftempo“ und „Actor Animationsrhythmus“ sind zwei separate
Aktionen. Die erste Strecke nutzt (2,2) und 24 Ticks pro Frame. Die
Rückstrecke nutzt (8,2) mit unverändertem Rhythmus. Eine zweite, gleich
langsame Hinbewegung nutzt 4 statt 24 Ticks pro Frame. Danach werden
die in Station 7 üblichen (8,2) und 2 Ticks pro Frame sowie die
Anfangsposition wiederhergestellt. Die Probe auf Escape bricht eine
tatsächlich sichtbare Bewegung ab; Animation, Tempo und endgültige
Position sind getrennte Script-Endzustände.

## Abgenommen am 04.12.2026

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47277848842/artifacts/15813384887) prüften denselben
aus dem normalen Studio heruntergeladenen und wieder geöffneten Stand.
Die beiden tatsächlich gespielten Spieldateien stimmen bytegenau mit
dem Browserexport überein.

| Gleiches 81-Pixel-Messfenster | Zeit | Sichtbare Posenwechsel |
| --- | ---: | ---: |
| X-Schritt 2, 24 Ticks pro Kostümframe | 1,355 s | 1 |
| X-Schritt 8, 24 Ticks pro Kostümframe | 0,372 s | 0 |
| X-Schritt 2, 4 Ticks pro Kostümframe | 1,344 s | 10 |

Nach Escape hatte der Pilot nach 0,278 s dieselbe sichtbare Position
und denselben Raumzustand wie nach dem regulären Ablauf. Der ursprüngliche
und der nach Save/Load fortgesetzte Endlauf bestanden (je Exit-Code 0).
Der Setter für die Laufgeschwindigkeit wird nach der Rückpositionierung
und vor dem erneuten Drehen aufgerufen: native Richtungseinstellung kann
sonst den abgebrochenen Lauf wieder anstoßen.

**Noch offen:** Sichtproben für Y und Diagonalen, Grenzwerte sowie weitere
Kostümabläufe. Die akzeptierten Werte bedeuten keine universelle Freigabe.
