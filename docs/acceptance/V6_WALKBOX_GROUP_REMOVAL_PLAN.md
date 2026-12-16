# Mehrere Laufbereiche zusammen entfernen

**Umgesetzt und geprüft (Teilnachweis für 2-V6).** Beim Umbau eines Raums mehrere alte
Laufbereiche in der vorhandenen Mehrfachauswahl markieren,
die verbleibenden Bereiche prüfen und das Entfernen einmal
bestätigen. Rückgängig stellt die gesamte Auswahl in einem Schritt
einschließlich Verbindungen und Abfragezielen wieder her.

[ScummC-Boxedit][boxedit] entfernt eine Mehrfachauswahl mit einem
Verlaufseintrag. Der erste Umfang gilt für ganze Polygone, nicht
für das getrennte Löschen mehrerer einzelner Eckpunkte. Wenn ein
Rätsel oder eine Interaktion einen betroffenen Bereich abfragt,
zeigt der Editor den Bezug und speichert keine Teiländerung.
Nicht sicher rekonstruierbare native BOXM-Routen bleiben unangetastet.

## Nachweis im regulären Studio

[Browser- und ScummVM-Lauf 49021317945][beleg], Job 150783374784,
am Produktstand `e911e11` (der Diagnose-Commit ergänzt ausschließlich
den Workflow). Zehn gezielte Modell-/Verlaufstests sind grün.

- Station 7: Im Raumeditor Laufbereiche 2 und 4 ausgewählt. Die Vorschau
  verändert das Projekt nicht. Nach Bestätigung bleibt derselbe östliche
  Abfragebereich erhalten; seine Nummer wechselt von 3 auf 2.
- Einmal Rückgängig stellt exakt das Ausgangsprojekt wieder her.
  Wiederholen reproduziert das bearbeitete Projekt bytegenau; eine neue
  430-px-Sitzung öffnet und speichert es ebenfalls unverändert.
- Desktop und Handy exportieren dasselbe ZIP (SHA-256
  `b340d25491631b154014fa1fbaa77405eebdcd141d593fc05f33bc5647141228`).
  Im unveränderten ScummVM ergibt dieselbe Abfrage außerhalb 0 und im
  östlichen Bereich 1. Beide Referenzenden funktionieren, der
  Kontrollspielstand bleibt unverändert.
- Geprüftes Artefakt 16636424412, SHA-256
  `13971c45c84870277b488ec1e03e8bab6a79456da7ac24f010dc331aefc72e97`.

Kein neuer Editorbereich, kein spezielles Dateiformat und keine
eigenständige formale Pflichtabnahme.

[beleg]: https://github.com/nauen/adventure_studio/actions/runs/49021317945/artifacts/16636424412
[boxedit]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/boxedit.c#L1275-L1312
