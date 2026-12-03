# Benannte Walkboxen

Im [ScummC-boxedit](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/boxedit.c#L1766-L1779) schreibt der Name optionale Bytes in den benannten Boxeintrag. Der [Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L550-L564) meldet den Namen im Raum-Namensraum an. Original-BOXD-Einträge selbst haben kein Namensfeld. Studio darf das Originalformat nicht still ersetzen, nur um einen Namen anzunehmen.

Im Raumeditor werden vorhandene UTF-8-Namen als Text angezeigt. Andere Originalbytes bleiben erhalten und werden als Hexwert angezeigt; nur bewusstes Überschreiben oder Löschen ändert sie. Maximal 255 UTF-8-Bytes und kein Nullzeichen wegen nativer Layoutgrenze; keine neue Längenquote für Zeichen. Eine alte Auswahl im selben Raum darf nach Austausch oder Löschen der Box keine andere Box umbenennen. Keine Geometrie, Routen, Flags oder SCAL-Daten durch Umbenennung verändern.

Abnahme: in der bestehenden Leuchtturm-Werkstatt die ausgewählte Box mit einem UTF-8-Namen versehen, speichern, erneut öffnen und die Original-Namensbytes in der exportierten Boxdatei prüfen. Der native Raum bleibt abgesehen vom Namenseintrag in der Autorenressource unverändert; verlinkte BOXD-, BOXM- und SCAL-Blöcke und Endlauf prüfen. Namen löschen bzw. Rückgängig ausführen und ausdrücklich Original-BOXD nicht konvertieren. Reine Modelltests sind keine Browser- oder Spielabnahme.

## Isolierter Compiler-Nachweis

[Vergleich mit unverändertem ScummC](https://github.com/nauen/adventure_studio/actions/runs/47200613900/artifacts/15772921081) auf der typisierten Projekt- und Exportstufe: `Südgang` bleibt in der Autorenressource bytegleich als UTF-8 (`53c3bc6467616e67`). Der Link enthält unveränderte BOXD-, BOXM- und SCAL-Blöcke. Der Test ist noch keine Browserabnahme oder Freigabe zur Integration.

## Abnahme im vorhandenen Leuchtturm

[Chrome und der exakte native Export](https://github.com/nauen/adventure_studio/actions/runs/47202434045/artifacts/15772218376) weisen die Namensbytes `53c3bc6467616e67` nach dem Wiederöffnen und Download nach. Löschen und Rückgängig funktionieren im regulären Raumeditor; Original-BOXD blieb geschützt. `tentacle.000` und `tentacle.001` sind bytegleich zum bereits in ScummVM gespielten Leuchtturm, daher ist kein redundanter zweiter Endlauf für dieselben Spieldateien nötig. Der tägliche Leuchtturm-Regressionslauf führt denselben Browser-/Compiler-Vergleich weiter.
