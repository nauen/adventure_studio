# Station 7: Ein Rätsel reagiert auf tatsächliche Figurenbewegung

Dieser Teilablauf für **2-V6** ist nachgewiesen; vollständige v6-Abdeckung bleibt offen. Der Ablauf darf auf einen
angelaufenen Patrouillenweg reagieren, ohne einen Timer oder eine separate
Variable zu pflegen. Die schon vorhandene Aktion „Auf Actor warten“
blockiert ihre Folgeaktion; eine Bewegungsbedingung entscheidet dagegen
sofort, welcher von mehreren sichtbaren Rätselwegen gerade gilt.

- [ScummC isActorMoving](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L260-L268)
  liest [native Bewegungsflags](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1579-L1582).
  Den Wert daher mit null vergleichen, nicht mit genau 1. Das beschreibt
  den laufenden nativen Bewegungsablauf, nicht zwingend eine Verschiebung
  in diesem einzelnen Frame. Außerhalb des aktuellen Raums darf „in
  Bewegung im Raum“ nicht als ja erscheinen. Bedingungen für „steht hier“
  und „nicht im Raum“ bleiben getrennt.
- Im regulären Editor beim Statuspanel im Technikgang für das freie Verb
  **Open** zwei disjunkte Varianten erstellen. Vor dem Alarm steht der
  Wartungsroboter: dieselbe Aktion zeigt „Inspektion bereit“. Während des
  vom bestehenden Alarm-Push ausgelösten Wegs zeigt sie „Roboter unterwegs“.
  Nach der Ankunft zeigt sie wieder „Inspektion bereit“. Zustände an zwei
  sichtbar unterschiedlichen, unbenutzten Palettenmarkern ausweisen.
  Das bestehende Statuspanel-Push quittiert wie vorher, das Pull aus
  der Kostümprüfung bleibt davon unabhängig.
- Speichern, frisch öffnen und exakt dieses Projekt verlinken. Zuordnung
  der benannten Figur und des Zweigs im Browser erneut ablesen. In Stock
  ScummVM drei echte Bedienvorgänge prüfen, während derselbe Roboter am
  Start, auf dem Weg und am Ziel beobachtet wird. Nicht allein aus
  verstrichener Zeit, Markern oder einer gespeicherten Zustandszahl auf
  Bewegung schließen. Falls die normale Bewegung für einen verlässlichen
  Prüfzeitpunkt zu kurz ist, den vorhandenen Tempo-Regler in derselben
  Editor-Datei nutzen und das geänderte Tempo sichtbar belegen.
- Das Signal des Alarm-Panels, Sound und native Bewegung, die reguläre
  Quittierung sowie beide ursprünglichen Endläufe bleiben bestehen.
  Vorbereitung verwendet keine andere Referenzdatei und startet
  keinen parallelen Editor-Umbau. Andere Bewegungsflags oder externe
  Räume nur nach separater Prüfung als belegt führen.

## Abnahme

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47466465965/job/145504388664)
speichert, öffnet erneut und exportiert beide regulär angelegten Varianten.
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47469603946/job/145514712131)
prüft genau diesen Export über dessen Dateiprüfsummen: cyan bei X287,75,
rot mitten auf dem Weg bei X118,75 und erneut cyan am Ziel bei X55,75.
Der alte Alarm bleibt sichtbar und hörbar. Beide bisherigen Endläufe bestanden.
