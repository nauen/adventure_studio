# Ein vorhandenes klassisches Kostüm als bearbeitbare Animation übernehmen

**Abgenommen für den unten belegten klassischen COST-Umfang.** Der COST-Viewer zeigt Bilder,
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

## Nachweis im regulären Studio

[Reproduzierbarer Browser- und nativer Nachweis](https://github.com/nauen/adventure_studio/actions/runs/48813293535/artifacts/16539825058):
COST 2 und die PALS der Schleuse gewählt, eine neue Kopie übernommen, in der
gewöhnlichen Animationsfolge den Ost-Gang umgedreht und das neue Kostüm der
Pilotin zugewiesen. Gespeichert und in einer frischen Sitzung wieder geöffnet.
Quellkostüm und die übrigen Animationen blieben erhalten. Desktop und
430-px-Chrome exportierten bytegleich:
`373ddad4a5b1190ad57dc718a3a8216e0d136afd2c66f00259ccd7c74b0e6ffd`.

Im daraus gelinkten Paket trägt die Pilotin COST 4. In unverändertem ScummVM
sind die Ost-Bilder umgedreht, der West-Gang und die nicht wiederholte Geste
unverändert. Beide ursprünglichen Enden und der Kontrollspielstand bleiben
erhalten. Ergänzende Modelltests prüfen u. a. getrennte Spuren, erhaltene
Palettenplätze und die Ablehnung nicht verlustfrei darstellbarer Daten.

**Noch offen:** Automatisches West-Spiegeln, Bildvorschub und nicht ohne
Umnummerierung speicherbare Animationsnummern werden begründet abgelehnt.
Das sind Grenzen des aktuellen Studio-Autorenwegs, keine Zielgrenzen von v6.
