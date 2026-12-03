# Rückgängig und Wiederholen im Raumeditor

ScummC boxedit führt [Rückgängig/Wiederholen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/boxedit.c#L1690-L1750) als Autorenaktionen. Geometrie, Auswahl, Löschen, Name, Ebene, Maßstab und Flags werden als eigene Einträge behandelt. Der Studio-Entwurf trennt bewusst den ungespeicherten Eckpunktentwurf von Änderungen am aktiven Projekt. „Letzten Eckpunkt entfernen“ ist kein Undo der gerade übernommenen Laufzone.

## Erster sichtbarer Autorenpfad

In der Leuchtturm-Werkstatt eine Seitenbox verbinden, als unsichtbar markieren und entfernen. „Rückgängig“ stellt die gelöschte Box mitsamt ihren Originalbits und exakt den vorherigen Verbindungen wieder her. „Wiederholen“ entfernt sie erneut. Auswahl und Vorschau zeigen danach tatsächlich gespeicherte Werte. Ein zuvor anderswo verschobener Gegenstand und Story-Änderungen bleiben unverändert. Browser-Speichern, Wiederöffnen und native Exportprobe prüfen in der wiederhergestellten Variante den sichtbaren Boxzustand und in der entfernten Variante die Laufgrenze sowie die bisherigen Enden.

## Datengrenze

Pro Benutzer und aktivem Projekt und Raum nur übernommene Editoraktionen verfolgen; Dialoge und Änderungen anderer Räume sind keine Walkbox-Historie. Eine Aktion fasst Boxliste, aktive BOXM- und SCAL-Daten, gespeicherte Repräsentation und bei Bedarf die zugehörigen Rätselsperren atomar zusammen; eine Boxnummer darf beim Rückgängig nicht auf eine andere Rätselbox zeigen. Ein neuer Dateiaustausch ist ebenfalls eine einzelne übernommene Aktion. Bei einem konkurrierenden Wechsel des betroffenen Raumstands keine alte Version darüber schreiben, sondern die veraltete Aktion klar kennzeichnen. Nur effektive Änderungen zählen; eine neue Aktion nach Rückgängig ersetzt den Wiederholzweig. Das erneute Öffnen hält den aktiven Projektstand, nicht die ungespeicherte Rückgängig-Liste, wie beim Originaleditor.

Test zuerst: Add/Flag/Remove/Undo/Redo; anderer Raum und Story bleiben erhalten; gleichzeitige Änderung in denselben betroffenen Feldern wird abgewiesen; Boxgebundene Rätsellogik und exakte Original-BOXD-/BOXM-Daten bleiben überprüfbar. Weitere Auswahl-, Namens-, Masken- und Maßstabsschritte getrennt verifizieren. Kein Funktionsnachweis aus diesem Plan.

## Abnahme im vorhandenen Leuchtturm

[Chrome und genau sein ScummVM-Export](https://github.com/nauen/adventure_studio/actions/runs/47201430540) stellten nach einer Löschung die zusätzliche Werkstatt-Walkbox mit ihrer BOXM-Verbindung und dem Unsichtbarkeitsbit wieder her. Der getrennte Download der wiederhergestellten Boxdatei bestätigt diese Bytes. Wiederholen entfernte sie erneut. Beim Öffnen des gespeicherten Projekts in derselben Sitzung begann dessen Historie leer; anderer Raum und übrige Projektinhalte blieben unverändert. Stock ScummVM bestätigt den beabsichtigten Laufgrenzfall und beide bisherigen Endläufe. Die reguläre Leuchtturm-Regression führt den Pfad weiter. Nicht als allgemeines Story-Undo oder mehrfache Boxauswahl ausgeben.
