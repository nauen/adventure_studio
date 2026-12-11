# Ein vorhandenes klassisches Kostüm als bearbeitbare Animation übernehmen

**Vorbereitet, nicht umgesetzt.** Der vorhandene COST-Viewer zeigt Bilder,
Ebenen und Abläufe mit einer gewählten Palette; der Figuren-Editor kann
eigene Animationen erstellen. Der fehlende Autorenweg ist, eine vorhandene
Animation mit ihren Einzelbildern und Richtungsabläufen im normalen
Kostümeditor weiterzubearbeiten, ohne alle Bilder und Schritte erneut
zusammenbauen zu müssen. Ein Download als Rohblock oder eine flache
Vorschau ersetzt das nicht.

## Kleiner durchgehender Autorenweg

Im vorhandenen Kostümwerkzeug eine vorhandene klassische COST-Datei und
die passende Farbpalette wählen, als **neues** Kostüm übernehmen und
dessen Bilder, Ausrichtung, Anker und Schrittfolge im normalen Editor
ändern. Keine benutzte Figur, Palette oder Animation durch die Übernahme
überschreiben. Exportierte Bilder nicht in RGBA reduzieren: lokaler Platz
0 ist transparent, andere Plätze müssen unterscheidbar bleiben. Die Palette
ist eine ausdrückliche Zuweisung: Die Archivposition eines Kostüms sagt
nicht, welche Raumpalette die gewünschten Farben enthält.

- Die vorhandenen COST-Leser für Bildpositionen, Palettenplätze,
  Richtungsslots, Ebenen und Schleifen wiederverwenden. Vor einer
  Übernahme alle referenzierten Bilder und Kommandos auf verlustfreie
  Darstellung prüfen. Keine unbekannten Schritte überspringen, keine
  Palette stillschweigend austauschen.
- Richtungen und Animationsnummern getrennt behandeln: Das gespeicherte
  COST benennt den Richtungsslot, nicht den sprechenden Animationsnamen.
  Der gepinnte [ScummC-Parser](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/cost_parse.y#L181-L204)
  hat eigene Standardnamen und -nummern. Die UI darf sichere Namen
  anbieten, aber keine ursprünglichen Namen erfinden. Mehrere verschiedene
  Posen derselben Figur bleiben getrennt.
- Klassisches West-Spiegeln und Bildvorschub stehen in der Ressource.
  Der [ScummC-Decoder](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_cost.c#L679-L698)
  nutzt das Flag und den Richtungsslot. Vor Annahme eines nicht verlustfrei
  darstellbaren Kostüms den konkreten Grund zeigen. Diese Varianten bleiben
  offene Abdeckung, keine v6- oder Scope-Grenze.

## Geprüfte Ausgangsfixture und Abnahme

Das exakte [Station-7-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/48795667899/artifacts/16528506574)
enthält den normal gespielten Export
`12475b66ad91bb0505d1d7513dc8359d4353d5df72fdd4ad05171ecbbb8e52a8`.
`room-2/COST-2` gehört zur Pilotin: drei Bilder, Richtungsslots 16–19,
32–35, 48–51, 64–67, 80–83 und 96–99. Der native Decoder stimmt bei
allen 28 Bildaufrufen in Größe, Anker und Übersetzung der deckenden
Palettenplätze mit dem gespeicherten Studio-Kostüm überein. Das Kostüm
nutzt eine Ebene, keinen Bildvorschub und kein automatisches Spiegeln.
Es hat eine Laufanimation mit zwei Bildern und eine nicht wiederholte
Signalpose. In der PALS der Schleuse entsprechen alle fünf deckenden
Signalfarben dem Studio-Original; die PALS in Raum 2 erzeugt fünfmal
Schwarz. Der Test darf deshalb nicht einfach die Palette aus Raum 2 nehmen.

Kleine Abnahme: Mit PALS aus Raum 5 als neues Kostüm übernehmen. Eine
sichtbare Signalpose bearbeiten, der Pilotin zuweisen, Projekt speichern
und mobil wieder öffnen. Gehschleife, unveränderte Ruhepose und die
bearbeitete Signalpose im regulären Export in unverändertem ScummVM
unterscheiden. Beide Station-7-Enden und den Kontrollspielstand
erhalten. Sicherstellen, dass eine abgelehnte Datei das Projekt nicht
ändert. Zusätzlich Quell-/Modelltests für getrennte Ebenen, fehlende
Bildreferenzen und die eindeutige Zuordnung der Richtungsslots.

## Umsetzungskandidat (noch nicht abgenommen)

Der getrennte Kandidat ergänzt eine bearbeitbare Kopie am Standard-Viewer.
Er löscht keine Figur oder Datei und benennt keine bereits vorhandene
Animation um. Modelltests vergleichen die drei tatsächlich vorhandenen
Bilder, native Indizes, Farben und Anker sowie Richtung und Schleife mit
ScummC-gebauten Dateien. Vor dem normalen Export- und Laufzeitnachweis
zählt das nicht als nutzbare Studio-Funktion.
