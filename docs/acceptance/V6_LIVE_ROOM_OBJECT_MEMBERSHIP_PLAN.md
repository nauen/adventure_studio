# Prüfen, ob eine Requisite im aktuellen Raum geladen ist

Ein Rätsel soll eine **vorübergehend aus einem anderen Raum geholte
Requisite** erkennen, ohne deren ursprünglichen Raum oder eine
parallel gepflegte Variable mit dem aktuellen Spielzustand zu
verwechseln. Beispiel: Ein Statuspult reagiert erst, nachdem die
Prüflampe in diesem Raum eingesetzt wurde; nach dem Verlassen und
erneuten Betreten reagiert es wieder anders.

## Konkreter Unterschied

- Das [gepinnte ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L924-L932)
  liefert `getRoomObjects` als eigenen v6-Builtin. [Unverändertes ScummVM
  2.8](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3311-L3328)
  nimmt nur den **aktuellen** Raum an. Es liefert die native
  Slot-Obergrenze in Eintrag 0, anschließend die ID der tatsächlich
  geladenen Objekte in den Slots 1 bis kleiner dieser Grenze;
  leere Slots zählen nicht.
- Das misst die Aufnahme in die aktuelle native Objektliste, **nicht**
  Bildsichtbarkeit, Besitz, Anklickbarkeit oder den ursprünglichen
  Dekorationsraum. Diese Eigenschaften bereits getrennt behandeln;
  insbesondere nicht aus einem ausgeblendeten Bild auf fehlende
  Raumpräsenz schließen. Die [Quellraum-Requisite von Station 7](https://github.com/nauen/adventure_studio/actions/runs/48117161330/artifacts/16193797308)
  ist als Platzierungs- und Rückkehrpfad schon belegt.
- Der native Aufruf verwendet Register 0, im gepinnten v6-Profil als
  `VAR_KEYPRESS` bekannt, und legt eine temporäre Liste an. Die
  Anwesenheitsfrage liest sie ohne Unterbrechung, gibt sie im
  selben Skript wieder frei und stellt den vorigen Registerwert her. Den Lebenszyklus im realen
  Export belegen; keinen allgemeinen Rohdaten- oder ID-Zugang anbieten.

## Erste kleine Abnahme

1. Im vorhandenen Bedingungseditor „Requisite in diesem Raum geladen“
   bzw. „nicht geladen“ und ein benanntes, gültig referenzierbares Objekt
   auswählen. Kein Raumwähler, der den nativen Aufruf mit einem
   fremden Raum ausführen könnte. Andere Referenzräume und echte
   Speicher-/Laufzeitgrenzen getrennt dokumentieren.
2. Dieselbe Prüflampe vor dem Einsetzen, beim Einsetzen und nach der
   Rückkehr in demselben Raum abfragen. Die normale Platzierungsaktion
   ist der Auslöser, nicht ein Skript oder ein von Hand geänderter
   Spielstand. Ein dort dauerhaft vorhandenes Vergleichsobjekt bleibt
   durchgehend positiv. Bei verdeckter Grafik keine Sichtbarkeit
   versprechen.
3. Im normalen Desktop-Studio speichern, bei 430 px wieder öffnen,
   denselben Export im unveränderten ScummVM prüfen. Der zugehörige
   Test kontrolliert zusätzlich, dass die temporäre Liste nach der
   einzelnen Abfrage freigegeben wird und beide ursprünglichen
   Stationsenden erhalten bleiben.

Vorbereitung nach Quellenprüfung; noch kein Studio- oder Laufzeitbeleg
für die Anwesenheitsabfrage.

Die [isolierte Prüfszene](../../tests/fixtures/v6_live_room_object_membership.scc)
unterscheidet vor Einsetzen, geladen und nach Rückkehr. Das feste
Vergleichsobjekt besitzt keinen aktiven Bildzustand und ist dennoch im
Raum geladen. Der [isolierte Lauf](https://github.com/nauen/adventure_studio/actions/runs/48372686674/artifacts/16316338549)
bestätigt Abwesenheit, Einsetzen und Verschwinden nach Rückkehr,
das feste Objekt bei inaktivem Bildzustand und den wiederhergestellten
Registerwert. Der Editorpfad ist noch nicht angebunden.

## Nachweis im regulären Studio

[Browser- und Laufzeitbeleg](https://github.com/nauen/adventure_studio/actions/runs/48375269761/artifacts/16323236966): Die Bedingung wurde im normalen Interaktionseditor gespeichert und am Handy erneut geöffnet. Desktop und Handy erzeugen denselben Export. Die Prüflampe ist vor Platzierung nicht geladen, danach geladen und nach erneutem Betreten wieder nicht geladen. Beide ursprünglichen Enden und der Kontrollspielstand sind unverändert.
