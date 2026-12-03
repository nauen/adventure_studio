# R14: Bildschirmwackeln als native Studio-Aktion

Ein Ziehen am bestehenden Alarm-/Evakuierungspanel in Station 7 soll
sichtbar erschüttern, ohne danach Raumansicht, Rätsel oder das Ende zu
verändern. Dazu im normalen Editor zwei verschiedene Aktionen um einen
Warteschritt platzieren: **Bildschirmwackeln starten**, **Warten**,
**Bildschirmwackeln stoppen**. Im bestehenden Sequenzmodell speichern,
neu öffnen und über den normalen SCUMM-v6-Export spielen.

Die zuletzt gesetzte Shake-Einstellung ist der beabsichtigte Endzustand
der Sequenz. Escape während des Warteschritts übernimmt diesen Zustand
ohne erneutes Wackeln oder Warten. Enthält eine Sequenz keine Shake-Aktion,
verändert ihr Skip-Pfad den Effekt nicht. Keine zusätzliche Spielruntime;
der Compiler schreibt die originalen v6-Builtins.

[ScummC-Quellvertrag für setShakeOn und setShakeOff](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/setShakeOn.xml).

## Abnahme

[Chrome, unveränderter Browserexport und beide ScummVM-Endläufe](https://github.com/nauen/adventure_studio/actions/runs/47136806487/artifacts/15743220728) bestanden. Die unbewegte Kulissenkante stand vor und nach dem Effekt bei Y=214 und bewegte sich im normalen Lauf sichtbar bis Y=208. Escape wurde im zweiten Lauf nach beobachteter Verschiebung ausgelöst; die Kante kehrte zu Y=214 zurück.

- Editor: beide Aktionen hinzufügen, speichern, dieselbe Datei herunterladen
  und neu öffnen. Reihenfolge und unveränderte andere Aktionen prüfen.
- Native Laufzeit: mehrere Frames während des Effekts müssen unterschiedliche
  vertikale Positionen derselben unbewegten Kulissenkante zeigen. Vor
  dem Auslösen und nach dem Stoppen muss die Kante stabil auf derselben
  Höhe liegen. Kamera- und Figurenbewegung nicht als Shake werten.
- Zweiter frischer Lauf: Escape nach beobachtetem Shake und vor Ende der
  Wartezeit. Das Bild muss wieder stabil sein, der notwendige Spielzustand
  und der ursprüngliche Weg zum Ende müssen vorliegen.
- Fade und andere Übergangseffekte sind eigenständige R14-Fälle und
  werden hier nicht als fertig gewertet.
