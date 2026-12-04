# Leuchtturm: Exakte Palettenplätze eines Objektbildes erhalten

**Abgenommen für die IM01-Hafennotiz.** Das vorhandene RGB-PNG-
Formular für Objektbilder bleibt ein eigener Weg. Es kann gleichfarbige
Einträge nicht auseinanderhalten. Ein indiziertes BMP/PNG muss dagegen
die tatsächlich gespeicherten Plätze unverändert transportieren. Das ist
z. B. für das Objekt-Hintergrundschlüssel-Verfahren wichtig: Der Compiler
vergleicht den Palettenindex, nicht RGB-Farbgleichheit.

1. Im [bereits abgenommenen Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/47120175207/artifacts/15731214635)
   über den bestehenden exakten Hintergrundimport denselben Hafen
   zurückladen. Die einzige Änderung ist ein tatsächlich unbenutzter
   zusätzlicher Palettenplatz mit derselben Farbe wie Platz 2.
2. Die bestehende Hafennotiz hat 196 Innenpixel und 60 Rahmenpixel.
   `tests/indexed_object_slot_fixture.py` erzeugt zwei Bilddateien mit
   jeweils 98 Innenpixeln auf jedem der beiden gleichfarbigen Plätze.
   Beide Bilder sehen exakt gleich aus, benutzen aber an jeder
   Innenposition unterschiedliche Indizes. Eine dritte Datei belegt
   denselben zusätzlichen Platz absichtlich mit einer anderen Farbe.
3. Über den vorgesehenen Studio-Weg ein indiziertes Objektbild für
   den ausgewählten Zustand überprüfen. Falsche Maße, nicht vorhandene
   oder anders belegte benutzte Palettenplätze benennen und ohne
   Projektänderung abweisen. Exakt geprüfte Datei erst nach ausdrücklichem
   Übernehmen speichern. Unbenutzte Eingabe-Farbtabellenplätze sind kein
   Grund zum Ablehnen. Nie stillschweigend neu indizieren oder
   Raumpalette, Objektposition, Verben und Masken verändern.
4. Frisch laden, gespeicherte Pixelindizes und native Bilddatei messen.
   Anschließend Platz 2 im normalen Studio als Objekt-Hintergrundschlüssel
   setzen. In unverändertem ScummVM zeigt Datei A genau 98 Hintergrundpixel
   und Datei B die anderen 98. Beide lassen denselben Rahmen stehen.
   Der vorhandene Leuchtturm-Weg und beide Endläufe bleiben erreichbar.

Die Vorbereitung sicherte das reale Ausgangsprojekt und das unabhängige
Unterscheidungskriterium. Der Nachweis für weitere Zustände bleibt offen.

## Gemessene Modelllücke vor der Implementierung

Im exakten vorhandenen Hafen sind die getrennten Indizes 2 und 24
zunächst mit 98/98 Pixeln im Modell erhalten. Die bestehende
Story-Zusammensetzung für ein authoriertes RGB-Grundbild führt die beiden
visuell gleichen Plätze anschließend zu 196/0 zusammen. Das ist bei
RGB-Import erwartbar, aber für den neuen Index-Import Datenverlust.
Der neue Autorenweg braucht deshalb eine ausdrückliche Kennzeichnung
pro Bildzustand und muss die verwendeten Plätze bei der
Story-Zusammensetzung bewahren, auch solange kein Hintergrundschlüssel
gesetzt ist. Ohne diesen Schutz genügt ein grüner reiner Datei-Importtest
nicht. Bei einer tatsächlich inkompatiblen Raum-Palette gezielt am
betroffenen Objekt und Palettenplatz stoppen, nicht andere Zustände
still umcodieren.

Der kleine unabhängige SMAP-Prüfer unter `tests/opaque_object_smap_probe.py`
hat die bestehenden 256 Indizes der Hafennotiz aus dem tatsächlich
verlinkten Spiel vollständig gegen das Autorenbild abgeglichen. In der
späteren Abnahme muss dieser Binärnachweis die farbgleichen Indizes
auseinanderhalten. Er dekodiert nur die ausdrücklich unterstützten
deckenden Raw- und Zigzag-Modi; eine andere Kodierung soll den Test
sichtbar anhalten, nicht einen RGB-Ersatzpfad auslösen.

Für die Umsetzung den Indexmodus pro Bildzustand im Projekt speichern.
Beim ausdrücklich gewählten RGB-Ersatz nur die Kennzeichnung dieses
Zustands löschen. Das Verhalten für alte Projekte ohne Indexmodus darf
sich nicht ändern. Vor dem Anwenden zusätzlich den Raum, die Objekt-ID,
den Bildzustand sowie Dateibytes und Projektrevision mit der Vorschau
abgleichen. Anschließend den normalen Story-Sync und den Compilerexport
als getrennte Abnahmeschritte prüfen.

Der erste Nachweis betrifft die bestehende IM01-Hafennotiz. Die bereits
vorhandenen Studio-Regeln für IM02/IM03 bleiben dabei erhalten; sie
sind kein Nachweis nativer Unmöglichkeit weiterer Objektvarianten.
Zustände an Dekorationen, Rätselobjekten, Ausgängen und eigenen Masken
getrennt nachweisen, statt ungetestete Fälle als nicht zum Scope
gehörig einzustufen.

## Tatsächliche Abnahme

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47287135318/artifacts/15819841967) bestätigten die originalen
Palettenplätze nach Speichern und Wiederöffnen. In den realen
verlinkten Spielen wurden bei BMP und PNG jeweils 98 Pixel mit
dem Hintergrund gefüllt, während die anderen 98 gleichfarbigen Pixel
und derselbe 60-Pixel-Rahmen unverändert blieben. Die beiden
geänderten Mengen sind disjunkt; zusammen umfassen sie exakt die
196 Innenpixel. Beide ursprünglichen Endläufe im BMP-Export liefen
mit Exit-Code 0 durch. Die PNG-Kopie belegt das native Bild, nicht
einen zweiten vollständigen Endlauf.
