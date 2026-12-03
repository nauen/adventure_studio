# boxedit-Abgleich: Laufbereiche gezielt entfernen

Das [ScummC-Referenzwerkzeug](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/boxedit.c#L1711-L1729) kann Boxen anlegen, die Auswahl entfernen und Änderungen rückgängig machen. Studio kann im gemeinsamen Raumeditor Boxen anlegen und Eckpunkte bearbeiten; das Leeren eines Entwurfs entfernt keine gespeicherte Box. Diese Abnahme behandelt das Entfernen und dessen Auswirkungen, nicht allgemeinen BOXD-/SCAL-Import, Flag-Bedienung oder vollständige Undo-Historie.

## Tatsächlicher Autorenweg

Im vorhandenen Leuchtturm den Hauptweg durch die Werkstatt erhalten und eine zusätzliche, für das Sicherungsrätsel nicht benötigte Seitenfläche im Raumeditor anlegen. Über dieselbe Walkbox-Vorschau die bestehende Seitenfläche auswählen, entfernen und sofort sehen, welche Boxen und direkten Verbindungen verbleiben. Das Projekt herunterladen, erneut öffnen und das daraus erzeugte SCUMM-ZIP in unverändertem ScummVM spielen. Vor der Entfernung ist der Seitenkorridor begehbar, danach nicht; Hauptweg, Ankunft vom Hafen, Sicherungsrätsel, Rückweg und Ende bleiben möglich.

## Konsistenz des vorhandenen Modells

- Die sichtbare Box-Nummer ist ein dichter, raumbezogener BOXD-Index, keine stabile globale ID. Im bestehenden Projektformat bleiben Ecken, Flags, Z-Ebene und Skalierung der verbleibenden Boxen jeweils zusammen. Andere Räume sind unverändert.
- Explizite BOXM-Matrizen speichern den nächsten Hop, nicht nur das Ziel. Nach Entfernen eines Zwischenknotens darf weder ein alter Hop stehen bleiben noch eine direkte Verbindung durch die entfernte Fläche hinzukommen. Unabhängige direkte Verbindungen und zulässige Alternativwege bleiben erhalten. Box 0 bleibt der reservierte Eintrag.
- Wenn ein vorhandenes Rätsel genau die ausgewählte Box öffnet, darf das Löschen nicht stillschweigend die Rätselregel löschen oder umdeuten. Die Abhängigkeit benennen und die Änderung erst nach bewusstem Entfernen oder Verschieben der Bindung zulassen. Ein Gate **an einer anderen Box** darf bei neuer Nummerierung nicht auf eine falsche Box zeigen.
- Sonderfall letzte Box: Der bereits vorhandene Export ohne BOXD setzt Ego auf freie Bewegung. Die Oberfläche erklärt dies vor dem Entfernen. Gebundene Rätselboxen und importierte SCAL-Rohdaten werden nicht stillschweigend entfernt.

## Nachweise

1. Test zuerst: drei verbundene Boxen plus ein unabhängiger Seitenweg; mittlere Box entfernen und die erhaltenen direkten Kanten, unerreichbaren Ziele und jeden neuen Next-Hop vergleichen. Zweiter Fall: Gate an der gelöschten Box nennt die betroffene Regel und ändert kein Projekt. Dritter Fall: Gate an einer überlebenden Box wird deterministisch verschoben und behält seinen Zustand.
2. Versioniertes kombiniertes Studio-JSON und erzeugte BOXD-/BOXM-Quellen prüfen. Für ein nicht geometrisch ausdrückbares importiertes Routing keine stillschweigende Normalisierung verwenden.
3. In Chrome entfernen, herunterladen, erneut öffnen, und den exakt aus Chrome erzeugten Link-Export wiedergeben. Native Negativ- **und** Positivkontrolle getrennt nachweisen, damit ein komplett unlaufbarer Raum nicht fälschlich besteht.

Erster Einstieg: `author_room_walkbox`, `author_room_box_connections`, `_direct_box_links`, `author_room_walkbox_gate`; native Gate-Validierung in `scumm_assets.py`; Vorschau und Wiederöffnung aus [LH06](LH06_ROOM_WORKSPACE.md).

## Ergebnis (03.12.2026)

[Chrome → ScummVM, Artefakt 15748037406](https://github.com/nauen/adventure_studio/actions/runs/47143342918/artifacts/15748037406): Die zweite Werkstattbox und ihre Verbindung wurden vor dem Entfernen gespeichert; nach Entfernen und erneutem Öffnen exportierte das Studio nur den behaltenen Laufbereich. ScummVM maß beim Klick in den ehemaligen Seitenbereich X=38,25 bei einer entworfenen Grenze X=40. Die Ankunft X=102,25 entsprach der Vorlage X=104 innerhalb der nativen Messtoleranz. Die Sicherung und der Rückweg blieben verwendbar, beide Endläufe (durchgehend und mit Speichern/Laden) endeten regulär; die beiden Spieldateien waren bytegleich zum Browserexport. Die vorhandene tägliche Leuchtturm-Regression verwendet denselben Testpfad. BOXD-/SCAL-Dateiaustausch, Flags, Skaliermodus und Undo bleiben separat offen.
