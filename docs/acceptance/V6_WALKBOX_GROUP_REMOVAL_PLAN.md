# Mehrere Laufbereiche zusammen entfernen

**Vorbereitung (2-V6).** Beim Umbau eines Raums mehrere alte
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

**Sichtbarer Nachweis:** In Station 7 zwei nicht benötigte Bereiche
entfernen, während ein weiterer physisch derselbe Abfragebereich
bleibt. Nach einmaligem Undo stimmen Projekt und Zuordnungen mit
dem Ausgangspunkt überein. Nach erneut bestätigtem Entfernen
Desktop und 430 px bytegleich exportieren; im unveränderten ScummVM
die erhaltene Abfrage sowie beide bestehenden Enden prüfen.
Kein neuer Editorbereich, kein spezielles Dateiformat.

[boxedit]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/boxedit.c#L1275-L1312
