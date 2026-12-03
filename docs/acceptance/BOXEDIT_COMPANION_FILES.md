# BOXD, BOXM und SCAL als getrennte Begleitdateien

[ScummC boxedit](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools/boxedit.xml) kann Standard-BOXD und eine separate SCAL-Datei lesen. Ein nativer Raumexport kann zusätzlich die Matrix als eigenen BOXM-Block besitzen. Nach der Abnahme kompletter Dateien soll Studio diese vorhandenen Blöcke ohne manuelles Zusammenfügen prüfen und im selben Raum übernehmen.

- In der bestehenden Dateivorschau Geometrie, optionale BOXM- und SCAL-Datei mit den jeweiligen Bytes zusammenführen. Fehlende Begleitdateien exakt benennen; keine Routen, Skalierdaten oder Raumentscheidungen erfinden.
- Gleichlautende eingebettete und einzeln angegebene Blöcke sind unproblematisch. Widersprüche sofort anzeigen, nicht still ersetzen. BOXM-Zielindizes gegen die tatsächlich ausgewählte Geometrie prüfen.
- Native Originalreihenfolge und Box 0 erhalten, soweit bereits vorhanden; bei benanntem `boxd` die vorgeschriebene Compilerreihenfolge BOXM, SCAL erzeugen. Das ist eine sichtbare Zusammenstellung, keine Änderung an den Originaldateien.
- Im Leuchtturm den zuvor verlinkten Raum als drei getrennte Dateien in Chrome öffnen, Auswirkung anzeigen und erst dann übernehmen. Dieselben Routen und SCAL bis in ScummVM prüfen. Fehlt ein Block, darf „Übernehmen“ die aktive Geometrie nicht ändern. Einzelnes SCAL ohne BOXD bleibt der bestehende separate Pfad.

Der reine Zusammenführungsbaustein wurde mit getrennten und teilweise eingebetteten Dateien sowie fehlenden, widersprüchlichen und ungültigen Begleitblöcken getestet. Die Oberfläche und der verlinkte Vergleich sind nachstehend abgenommen.

## Abnahme im vorhandenen Leuchtturm

[Chrome und ScummC](https://github.com/nauen/adventure_studio/actions/runs/47205114742/artifacts/15772689821) übernahmen Geometrie, Routen und Perspektive aus drei eigenen Dateien. Solange BOXM und SCAL fehlten, benannte die Vorschau beide. Mit nur einer Routen-Datei fehlte SCAL weiterhin; ohne vollständige Vorschau war Übernehmen deaktiviert. Nach Speichern und Wiederöffnen enthielt der Download die drei geprüften Originalblöcke bytegleich. Die verlinkten `tentacle.000`- und `tentacle.001`-Dateien sind bytegleich zum bereits gespielten Original-BOXD-Export, inklusive reservierter Box 0. Die tägliche Leuchtturm-Regressionsprüfung vergleicht dieselben Arten von Artefakten und spielt nur bei unterschiedlichem Link erneut.
