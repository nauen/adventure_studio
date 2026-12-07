# Leuchtturm: Inventarraster an das Spiel anpassen (Plan, nicht abgenommen)

**Ziel:** Im regulären Werkzeug für das Inventar legen Autoren fest, wie
viele Objektbilder nebeneinander und übereinander sichtbar sind. Eine
Vorschau zeigt das Raster samt Blättern. Bestehende Projekte behalten ihr
unverändertes 4×2-Raster, ihre Bilder, Objekt-Reihenfolge und Rätselregeln.
Die Rastergröße begrenzt nur die sichtbare Seite, nicht den Inventarbestand.

Das klassische Layout reserviert 160×40 Pixel für dieses Raster. Die
vorhandenen Zellen benötigen inklusive Abstand 40×20 Pixel; dadurch
passen hier 1–4 Spalten und 1–2 Zeilen. Das ist eine Darstellungsgrenze
dieses Profils, keine SCUMM-v6-Grenze. Nicht Teil dieses ersten Durchlaufs
sind frei platzierbare Bedienelemente, andere Icon-Größen oder ein zweites
Eingabeprofil. Die übrigen Möglichkeiten bleiben in O09 offen.

## Kleinste vollständige Abnahme

1. Im normalen Inventarwerkzeug des Leuchtturms auf 2×2 umstellen;
   das unveränderte Standardraster separat als Vergleich exportieren.
   Das Projekt speichern, am Handy erneut öffnen und das Raster wiederfinden.
   Der Export übernimmt das Projekt ohne Zusatzskript oder Nacharbeit.
2. Im unveränderten ScummVM mindestens fünf durch Bilder unterscheidbare
   Gegenstände aufnehmen. Die ersten vier sind sichtbar; unten/oben
   blättert zwischen den Seiten. Ein Klick auf das sichtbare fünfte Objekt
   setzt das richtige Rätsel fort; das erste Objekt darf es nicht ersetzen.
   Beim Verbrauchen des letzten Objekts einer Seite wird wieder eine
   gültige Seite dargestellt. Die Bildschirmprobe prüft Bilder **und**
   die native Zielaktion, nicht bloß den erzeugten Quelltext.
3. Das Standardprojekt muss den bisherigen Rätselweg und Save/Load
   beibehalten; beim Testprojekt zusätzlich das Inventar nach Laden prüfen.
   Ein nicht passendes Raster darf sich nicht speichern lassen und
   erklärt die verfügbare Fläche. 0/1/volle Seite/Seitenwechsel in kleinen
   Tests, nur die repräsentativen Fälle im echten Spiel wiederholen.

Verträge: O09, ScummC `findInventory` und `getInventoryCount`;
verwende den vorhandenen Paging-Witness `scumm_inventory_paging_probe`
für zweite Seite und tatsächliches Benutzen. Er ist derzeit noch an die
Koordinaten der älteren Neun-Gegenstände-Fixture gebunden, kein
Leuchtturm-Autorenbeleg. Rendering- und Mausindex müssen dieselbe
Seitengröße verwenden; die Sprachzeile und die Verbleiste bleiben
unverändert.

**Technischer Vorlauf:** Der Quelladapter kann das Raster variieren und
verwendet Seitengröße und Slotbereich konsistent für Anzeige, Blättern
und Mausklick. Gezielte Tests und der gepinnte ScummC-Quelltext bestätigen
die Quellerzeugung; der ursprüngliche 4×2-Quelltext ist unverändert. Es
fehlen noch das kanonische Projektfeld, UI, Export-Anschluss und echte
ScummVM-Abnahme. Kein Fortschrittsgate aufgrund dieses Vorlaufs erhöhen.
