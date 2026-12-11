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

## Originale Animationsgruppen bleiben erhalten

[Der reproduzierte Fehler](https://github.com/nauen/adventure_studio/actions/runs/48823370964/artifacts/16542289329): ScummC speicherte die gewöhnliche
Laufgruppe 2, das Studio lehnte sie als bearbeitbare Kostümgruppe ab.
Die Ressource speichert die Gruppe getrennt von der Blickrichtung.
[Der Compilervergleich](https://github.com/nauen/adventure_studio/actions/runs/48824060710/artifacts/16541963602) bestätigt klassische Gruppe 2 und
eigene Gruppe 11 vor und nach erneutem Erstellen einer Kostümdatei.

[Browser- und Laufzeitnachweis](https://github.com/nauen/adventure_studio/actions/runs/48829976327/artifacts/16547576169): Ein COST mit den klassischen
Gruppen als Kopie geladen, Ost-Gang im normalen Editor geändert und der
Pilotin zugewiesen. Das lose COST nutzt bewusst das passende indizierte
Quell-BMP, nicht die bereits neu zugeordnete Raumpalette der verlinkten
Ressource. Alle drei originalen Bildvorschauen stimmen damit pixelgenau
überein. Das Projekt wurde gespeichert und mobil neu geöffnet. Der
bytegleiche Desktop-/Handy-Export
`aa9da7f4015f0042693f5988eb5272aa985fc4329a663b365b8b8fd7f6d18b53`
behält die bearbeitete Laufgruppe 2 und die unveränderte Geste in Gruppe
11. Stock ScummVM bestätigt beide Station-7-Enden und den Kontrollspielstand.
Bereits bestehende Kostüme werden dabei nicht umnummeriert. Fremde Namen
und abweichende Rollen, die nur in Skripten des Quellspiels stehen,
lassen sich aus einer isolierten COST-Datei nicht wiederherstellen.

**Noch offen:** Automatisches West-Spiegeln und Bildvorschub werden
begründet abgelehnt. Die Zuordnung klassischer Gruppen zu den separaten
Projektfunktionen „Als Spielfigur“ und dialoggebundenen Posen ist nicht
Teil dieser Abnahme. Die klassische Laufzeit reserviert Gruppe 62;
das ist keine nutzbare Animationsgruppe.

## Vorbereitung: Spiegelung und Verschiebung der folgenden Ebene

Der gepinnte [ScummC-Parser](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/cost_parse.y#L719-L760)
kennt `flags = FLIP;` und im Bildblock `move = { X, Y }`. Für klassische
PC-COSTs setzt ein klarer Flag-Wert die West-Spiegelung; der bisherige
Standard ohne Flag bleibt beim unveränderten Projekt gleich.

Der Vorschub verschiebt nicht das aktuelle Bild, den Actor-Standort oder
das nächste Animationsbild. [ScummVM zeichnet die Ebenen nacheinander](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/base-costume.cpp#L47-L56)
und [addiert dabei X bzw. subtrahiert Y für die folgenden sichtbaren Ebenen](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/costume.cpp#L883-L936).
Die gespeicherten Werte sind vorzeichenbehaftete 16-Bit-Zahlen. Eine
ausgeblendete oder leere Ebene darf nicht verschieben. Die Kosten der
Vorschau begrenzt nur der bisherige Bildspeichervertrag; das ist kein
Limit für den Dateiinhalt.

Dieser Vorbereitungsbranch ergänzt native Leser/Schreiber und
Vorschau-Geometrie. Ein 2-Ebenen-Test zeigt +6 rechts und +3 unten
bei `move = {6,-3}`; bei versteckter rückwärtiger Ebene entfällt
die Verschiebung. In West spiegelt auch der versetzte Bildbereich.
Die bisherige Darstellung nullwertiger, nicht spiegelnder Dateien
bleibt in den unveränderten Pixeltests gleich.

**Noch keine Studio-Abnahme.** Vor Integration in den normalen
Import müssen die Projektdatei und die normalen Formulare die
Importwerte beim Speichern, Öffnen und Ändern erhalten. Die UI
soll „West-Richtung spiegeln“ als Kostümeinstellung und den
Versatz der folgenden Ebene dort anbieten, wo der Bildanker
bearbeitet wird. Y im Editor in Bildschirmrichtung erklären; die
Quellwerte unverändert ausgeben. Die Vorder-/Hinterebene und eine
unveränderte zweite Richtung im echten Export prüfen. Die
laufende Aktionsleistenänderung berührt dieselbe zentrale
Projektdatei; ihre getesteten Produktionsblobs nicht überschreiben.

[ScummC-Quellnachweis](https://github.com/nauen/adventure_studio/actions/runs/48862960609/artifacts/16563127162):
Vier native Ausgaben isolieren Spiegelung und den signierten Vorschub.
[Wiederkompilierter Modell-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/48863302961/artifacts/16564400966):
Das unverändert übernommene native Ausgangskostüm mit beiden
Eigenschaften hat SHA-256
`22d7378a8b2d2125b094743bd8b8358d212f32882d373a372f6773f655973a84`.
Aus der bearbeitbaren Modellkopie erzeugt ScummC
`7d0ec36b2e1b750cdbb9e6ec777496a18c252892f4a73680b7cce3058ef162a3`.
Die Vordergrundebene hat genau den bearbeiteten X-Anker (+4).
West-Spiegelung, Vorschub (6, -3), hintere Ebene, originale
Palettenplätze und beide Richtungsspuren bleiben erhalten. Keine
Aussage über Speicherung im Projekt oder einen Studio-Spieltest.
