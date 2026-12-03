# boxedit-Abgleich: BOXD, BOXM und SCAL als Dateien austauschen

Das eigenständige ScummC-Werkzeug [lädt und speichert Laufbereiche](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools/boxedit.xml). Der nächste Autorenweg importiert eine vorhandene Datei in einen ausgewählten Raum, zeigt vor jeder Änderung Boxen, Routen und Skalierung, speichert das gemeinsame Studio-Projekt und bietet dieselben Daten wieder zum Download an. Ein Import darf keine Rätselbindung stillschweigend auf eine andere Box umhängen. Vorschau und Export müssen auf denselben tatsächlich geladenen Daten beruhen.

## Quelle und Formatschnitt

- [ScummC boxedit-Leser](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/boxedit.c#L192-L272): Namenseinträge im kleingeschriebenen `boxd`; gezählte native Einträge inklusive reservierter Box 0 im großen `BOXD`; Koordinaten signed little endian, Masken-/Flagbyte und 16-Bit-Skalierwort. Namen als Bytes lesen, bevor ein sichtbarer Zeichenkodierungsvertrag gewählt wird.
- [ScummC Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L524-L634): Der benannte Compilerpfad fügt Box 0 hinzu und verlangt unmittelbar folgende BOXM- und SCAL-Blöcke. Der native große Pfad ist davon zu unterscheiden.
- [ScummVM BOXM-Interpreter](https://github.com/scummvm/scummvm/blob/f7e4d1fe80cb7b9e2374f511d3bac626cb806d30/engines/scumm/boxes.cpp): Optionaler führender FF-Marker; Zeilen in Dreiergruppen und FF-Trennzeichen, Werte sind Next Hops und keine bloße Nachbarschaftsliste. Keine implizite Neuberechnung beim Lesen. SCAL speichert vier native Sätze aus S1/Y1/S2/Y2; unbekannte/noch nicht editierbare Werte unverändert erhalten.
- Blöcke ohne Kopplung nicht zu einem Spielergebnis uminterpretieren: Eigenständiges SCAL ist ein zulässiger Importkandidat, ersetzt nicht Geometrie oder Routing. Ein unvollständiges großes BOXD ist als Extrakt lesbar, ist aber keine vollständige .box-Datei für den benannten Compilerweg.

Erster Nachweis: Dateien ohne Projektänderung deterministisch lesen, vor einem UI-Import Herkunft und ungeprüfte Eingaben trennen. Danach UI-Vorschau, Roundtrip ohne Datenverlust und unveränderter ScummVM-Export mit echter Bewegung und Perspektive. Keine Abnahme von Austausch, Namensbearbeitung oder Undo aus reinen Parser-Tests ableiten.

## Vorbereitungsstand

[GitHub Actions](https://github.com/nauen/adventure_studio/actions/runs/47172936482) verifiziert RED vor dem Reader, sieben Parserfälle und die vier tatsächlich für den [nativen BOXD-Vergleich](https://github.com/nauen/adventure_studio/actions/runs/47160558579/artifacts/15752408399) benutzten ScummC-Eingabedateien. Namen, Masken-/Flagbyte, Skalierwort und Rohdaten bleiben beim Lesen erhalten. Noch nicht in den Studio-Raumeditor integriert; keine Dateiaustausch-Abnahme.

Beim nächsten Schritt zuerst Modellvertrag für Namen und importierte reservierte Daten sowie eindeutig identifizierbare Rätselbindungen festlegen. Kein stilles Normalisieren oder ersetzendes Anwenden aus der Dateivorschau. Für späteren Wiederexport sowohl das original benannte .box-Format als auch den separaten SCAL-Block mit konkreten Rundreisen nachweisen.

### Verlustfreier Ressourcen-Roundtrip

Der Schreiber erhält die originale Blockreihenfolge, rohe Boxnamen, die reservierten nativen 20 Bytes, unveränderte komprimierte BOXM-Rohdaten einschließlich Marker und eigenständiges SCAL. Ein Widerspruch zwischen Dateilayout, Matrix und Rohdaten wird abgelehnt. RED reproduzierte den fehlenden Schreiber; anschließend bestanden zehn gezielte Modelltests. Die vier vorhandenen [nativen Harbor.box-Eingaben](https://github.com/nauen/adventure_studio/actions/runs/47160558579/artifacts/15752408399) ergeben für Lesen → Schreiben jeweils identische Bytes. Das ist noch kein Import in ein gespeichertes Studio-Projekt.
