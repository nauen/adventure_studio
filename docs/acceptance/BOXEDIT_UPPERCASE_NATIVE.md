# Original-BOXD: nativer Compilervertrag vor dem Studio-Autorenpfad

[ScummC-Quellstand `2f61ce0`](https://github.com/AlbanBedel/scummc/tree/2f61ce0f7b5051e920876dc4b71935dc99f38fff): Klein geschriebenes `boxd` setzt Box 0 automatisch ein. Der große Extrakt enthält Box 0 bereits. ScummC lädt bei diesem Pfad Routen und Perspektive nicht aus angehängten Blöcken, sondern benötigt eigene Raumparameter `boxm` und `scal`.

Der [isolierte Compile/Link-Test](https://github.com/nauen/adventure_studio/actions/runs/47188907494/artifacts/15766423987) hat die unmodifizierten Tools verwendet, die drei Dateien separat übergeben und im fertigen XOR-kodierten Spiel in genau einem Raum wiedergefunden. BOXD, BOXM und SCAL stimmen vollständig mit den Eingaben überein. Das absichtlich von der Compiler-Vorgabe abweichende Skalierwort 177 der reservierten Box 0 bleibt erhalten. Der Testkonverter verwendet jeweils nur die Originalbytes für BOXD, BOXM und SCAL; er erfindet keine fehlenden Blöcke.

## Anforderungen vor Studio-Integration

- Projektseitig reservierte Box 0 und die Dateireihenfolge nur optional speichern; die geometrischen Daten, Routen und Skalierwerte bleiben die aktiven Raumdaten. Keine pauschale Migration benannter Altprojekte.
- Separaten Compilerpfad aus dem Studio-Projekt erzeugen, ohne Quelldateien manuell zu bearbeiten. Der Testzwischenschritt in diesem isolierten Compilerbeleg ist kein Studio-Autorenpfad.
- Großen Extrakt im Raumeditor prüfen, übernehmen, speichern, wieder öffnen, bytegleich herunterladen und sein tatsächliches Spielverhalten inklusive bestehender Rätselsperren prüfen. Unvollständige Extrakte separat behandeln und in der Vorschau nicht implizit als Löschung fehlender Ressourcen werten.

## Umsetzung im Raumeditor

Die reguläre Dateivorschau übernimmt vollständige große BOXD-Dateien mitsamt BOXM und SCAL. Das Projekt merkt sich nur den reservierten Originaleintrag und die Blockreihenfolge zusätzlich zu den aktiven Raumdaten. Änderungen an einer Box bleiben beim Wiederausgeben sichtbar; eine benannte Boxdatei ersetzt das Extraktformat bewusst. Vorzeichenbehaftete Originalkoordinaten werden nicht abgeschnitten; die reguläre bildgestützte Punkteingabe behält ihren bestehenden Raumbezug. Fehlende Begleitblöcke führen noch nicht zur Übernahme. Beim Export leitet Studio die drei Compilerdateien aus dem Modell ab, ohne generierte Dateien nachzubearbeiten.

Die gezielte Browser-/ScummVM-Prüfung übernahm einen Extrakt aus der zuvor verlinkten Leuchtturm-Werkstatt, inklusive einem bewusst abweichenden Wort in Box 0 und SCAL vor BOXM. Die Chrome-Datei muss nach Speichern, Wiederöffnen und Download bytegleich bleiben. ScummVM prüft dieselben Spieldateien und die ursprünglichen Endläufe.

## Abnahme am vorhandenen Leuchtturm

Im [Chrome-/ScummVM-Durchlauf](https://github.com/nauen/adventure_studio/actions/runs/47195071395) blieb der ursprüngliche reservierte Boxeintrag mit Skalierwort 177 erhalten. Die geladene Datei behält beim erneuten Download auch die Reihenfolge SCAL vor BOXM. Der Compiler erhält dagegen die drei geforderten Einzeldateien aus dem Projekt, ohne von Hand zu ergänzende Ressourcen. In ScummVM bleiben Werkstattlaufgrenze, Unterschiede der Perspektivgröße und beide Endläufe belegt. Die tägliche Leuchtturm-Prüfung liest dazu die zuvor im selben Job verlinkten Referenzdaten. Unvollständige Extrakte sind noch nicht abgenommen.
