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

### Vertrag für Projektübernahme und native Abnahme

1. **Vorschau:** Raum, Dateityp, vorhandene und importierte Boxzahlen,
   Routen, Skalierung und betroffene Rätselsperren vor „Übernehmen“ zeigen.
   Eine neue Raumauswahl oder Änderung seit der Vorschau entwertet die
   Bestätigung. Nicht angegebene Blöcke sind keine Löschanweisung.
2. **Übernahme:** An gebundenen Boxnummern gleiche Eckpunkte, gleichen
   Laufkontext und keinen neuen statischen 0xC0-Konflikt verlangen; bei
   Unsicherheit die betroffene Rätselsperre nennen statt Nummern umzuhängen.
   Eigenständiges SCAL ändert weder Boxen noch Routing. Vorhandene typisierte
   Kurven in die Vorschau einbeziehen; niemals still zwei Skalierquellen halten.
3. **Projekt und Datei:** optionale, byteerhaltende Boxnamen und die
   tatsächlich importierte Ressourcenrepräsentation speichern, ohne die
   Ausgabe älterer Projekte zu ändern. Keine zweite unveränderliche Kopie der
   aktiven Geometrie beim Export verwenden. Komprimierte BOXM-Rohbytes nur
   dann erneut ausgeben, wenn ihr dekodierter Inhalt der aktuellen Matrix
   entspricht; nach einer Routenbearbeitung aus der aktiven Matrix erzeugen.
   Formatgrenzen (z. B. Originalnamen nur im kleinen `boxd`) anzeigen, statt
   bei der Konvertierung still Bytes zu verlieren.
4. **Compiler-Vertrag:** [ScummC setzt beim kleinen `boxd` Box 0 selbst ein
   und liest anschließend BOXM und SCAL](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L586-L633).
   Ein großer `BOXD`-Extrakt für exakt erhaltene Box 0 benötigt dagegen
   [separate `boxm`- und `scal`-Raumparameter](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L641-L646).
   Studio darf keine erfolgreiche Dateiübernahme als native Abnahme ausgeben.
5. **Negativ- und Spieltest:** realen Austausch am Leuchtturm in Chrome
   durchführen, abbrechen und Unverändertheit prüfen; bei Änderung im
   betroffenen Raum nochmals öffnen, gespeichert wiederöffnen, Datei
   herunterladen und mit dem Link-Ergebnis vergleichen. Eine Variante mit
   geänderter Laufgrenze und sichtbar anders skalierter Figur spielen,
   anschließend Rätselsperre, Rückweg und bisheriges Ende prüfen. Testfälle
   für nicht umhängbare Bindung und unveränderte Altprojektdateien ergänzen.

### Raum-Modell: benannte Box-Datei und eigenständiges SCAL

Die geprüfte Vorschau bindet Datei, konkreten Raum und Projektstand. Nur ausdrückliche Übernahme schreibt das Modell; ein anderer Raum oder eine geänderte Projektfassung erfordern Neuprüfung. Name, BOXM-Rohbytes und SCAL bleiben beim Wiederöffnen erhalten; die aktive Matrix entscheidet, ob deren Rohdarstellung noch passt. Standalone-SCAL lässt die Geometrie und die Routen bestehen. Eine importierte Geometrie darf keine gebundene Rätselbox ersetzen und muss weiterhin mit dem nativen Wiederaufbau der BOXM-Routen zusammenpassen. Alte Projekte gewinnen keine neuen Pflichtfelder. Das große extrahierte BOXD mit originaler Box 0 bleibt als eigener Raum-/Compilerpfad offen. Diese Tests sind noch keine Browser- oder Spielabnahme.

## Abnahme im Leuchtturm

- [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47190147021): eine vorhandene Werkstatt öffnen, eine benannte Boxdatei vor der Änderung prüfen, ausdrücklich übernehmen, speichern, erneut öffnen und bytegleich herunterladen. Ein zweiter Durchgang ersetzt nur die separate SCAL-Datei; Geometrie, Routen und übrige Räume bleiben unverändert. Spät eintreffende Upload-Ereignisse überschreiben die bestätigte Vorschau nicht. Andere Datei, anderer Raum oder anderer Projektstand müssen erneut geprüft werden.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47189143414/artifacts/15768525500): die exakten Linked-Dateien aus Chrome behalten die importierte Kante X=56, BOXM und SCAL. Ego stoppt auf X=55, ein Vergleich bei Y=95 und Y=135 misst 164 bzw. 468 Figurenpixel, und beide bisherigen Endläufe (normal sowie mit Speichern/Laden) enden mit Code 0. Die unabhängige Prüfung der vorhandenen Maschinenverdeckung blieb bei 556/0/596 Figurenpixeln erhalten. Der reguläre Leuchtturm-Regressionslauf erweitert diese exakten Schritte.
- Nicht aus diesem Pfad als abgenommen ableiten: groß geschriebene BOXD-Extrakte mit eigenem reserviertem Eintrag, sämtliche Skaliermodi, freies Umbenennen oder Undo. Dafür bleibt [der Original-BOXD-Compilerbeleg](https://github.com/nauen/adventure_studio/actions/runs/47188907494/artifacts/15766423987) getrennt von der Studio-Abnahme.
