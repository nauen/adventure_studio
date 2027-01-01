# Bildgenerierung und Palettenanimation (Architekturentscheidung)

## Ziel und aktueller Stand

Adventure Studio erstellt im regulären Raumeditor storygetriebene Bildaufträge.
Ein Bildanbieter kann fertige indizierte Pixel-Art oder ein Original-PNG
liefern. Ein RGB-PNG wird ausschließlich im ausdrücklich geprüften normalen
Studio-Bildworkflow für den nativen Raum aufbereitet. Der deterministische
Platzhalter bleibt die Grundlage unbebilderter Story-Räume; es gibt **noch
keine** direkte ComfyUI- oder RunComfy-Verbindung. Der Export erzeugt keine
neuen Bilder und kontaktiert keinen Anbieter.

## Grenzen und Verantwortlichkeiten

1. Die Story-Schicht gibt stabile Asset-IDs, Beschreibungen und Zielabmessungen
   vor. Identische, bereits freigegebene Assets werden wiederverwendet.
2. Ein austauschbarer `ImageProvider` liefert `IndexedImage` mit Pixelindizes,
   Palette, Abmessungen und `source_id`. Der vorhandene
   `FixtureImageProvider` ist offline und benötigt keine Credentials.
   Der Story-Compiler verwendet als Standard `DeterministicStoryImageProvider`,
   damit seine bisherigen Raumhintergründe byteidentisch bleiben. Mit
   `compile_story_to_scumm(story, image_provider=...)` können geprüfte
   Alternativbilder über denselben Compilerpfad eingesetzt werden.
3. Die Validierung kontrolliert Anzahl und Werte der Paletteneinträge,
   Bufferlänge, Pixelindex-Grenzen und Abmessungen. Der Content-Hash deckt
   Pixelindizes und RGB-Palette inklusive deren Reihenfolge ab.
4. Der SCUMM-Exporter verwendet diese Bytes unabhängig vom Ursprung.
   Das Spiel-Build darf keinen generativen Workflow starten.
5. Ein späterer ComfyUI-Adapter sendet einen versionierten Workflow an einen
   konfigurierten lokalen oder gehosteten Dienst, holt das Ergebnis ab und
   prüft es **vor** der Freigabe. Zugangsdaten dürfen weder ins Projektmodell
   noch in Logs oder CI-Artefakte gelangen.

`source_id` bezeichnet bei Testassets nur ihre Herkunft; bei echten
Generierungen sind zusätzlich Workflow-Hash, Modellkennung, Seed, Parameter
und Freigabestatus in einem versionierten Asset-Manifest zu speichern.
Der Bildanbieter selbst bestimmt die Pixel-Art-Auflösung und Farbpalette;
Adventure Studio darf Ergebnisse nicht stillschweigend neu quantisieren.
Ein nicht indiziertes Bild benötigt einen **explizit beauftragten**
Konvertierungsschritt mit eigenem Prüfbericht.

## Abgenommener normaler Bildauftrag und tatsächliche Ressourcenfreigabe

[Studio-Bildauftrag](https://github.com/nauen/adventure_studio/actions/runs/53171044225/job/164653288674) aus einem neuen Story-Raum
ableiten, externes Originalbild mit tatsächlicher Herkunft einreichen,
[regulär prüfen und übernehmen](https://github.com/nauen/adventure_studio/actions/runs/53173400842/job/164660728170). Der Auftrag unterscheidet
native Rastergröße und den normalen sichtbaren Spielbereich; die goldene
Vorschaulinie bei y144 wird nicht ins Spielbild geschrieben. Story-AssetRef
verweist auf den tatsächlichen eingebetteten indizierten Raumhintergrund;
Hash umfasst seine Pixel und notwendigen Palettenpräfix. Die Provenienz
enthält die angegebene Herkunft und den SHA256 des Original-PNG. Erweiterung
nur unbenutzter Palettenplätze ändert die Freigabe nicht. Quell-PNG und
freigegebene native Ressource sind unterschiedliche Artefakte; das Studio
speichert die eingebettete native Ressource ohne die ursprüngliche große
PNG-Datei zu duplizieren. Fehlende oder veränderte Ressource wird erkannt.
Bei bewusstem Neugestalten die Freigabe im normalen Bildauftrag ausdrücklich
aufheben; die Kulisse bleibt erhalten. Andere AssetRef-Rollen sind nicht
still implementiert. Keine erfundenen Provider-Parameter oder Seed-Angaben.
[Spiel und editierbares Projekt](https://github.com/nauen/adventure_studio/actions/runs/53173400842/artifacts/18415637810) und [Stock-ScummVM-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/53175528421/job/164667420350)
belegen den tatsächlichen Raum mit benutzbarer Rufzeichenkarte oberhalb der
Bedienleiste und dem vollständigen Spielweg.

## Zwei neue Originalräume und volle COST-Raumpalette

[Das letzte Sternzeichen](https://github.com/nauen/adventure_studio/actions/runs/53180091682/job/164681886411) entsteht als eigenständige
KI-Story. [Zwei tatsächliche Bildaufträge und Original-PNG-Freigaben](https://github.com/nauen/adventure_studio/actions/runs/53180091682/job/164681886490)
werden nacheinander im regulären Studio übernommen. Eine reine gemeinsame
Palettenerweiterung verhindert nicht die Gestaltung eines noch tatsächlich
unbemalten Fixture-Raums; bereits gemalte Kulissen bleiben geschützt.
Die beiden Ressourcennachweise überstehen die anschließende Objekt- und
Figurengestaltung. Am realen Projekt war eine native Kostümfarbe zu viel
für die bereits belegte 256-Farben-Raumpalette. [Der Figureneditor](https://github.com/nauen/adventure_studio/actions/runs/53186806613/job/164702833468)
prüft und zeigt eine explizite Anpassung der ausgewählten Costume
(1 Farbe) an stabile Projektfarben, ohne Raumgrafiken, Animationen
oder andere Kostüme zu verändern; der native Export bleibt strikt.
[Genau derselbe Export wurde vollständig in unverändertem ScummVM gespielt](https://github.com/nauen/adventure_studio/actions/runs/53186806613/job/164703922596).

## Palettenanimation

SCUMM v6 bietet mit `setRoomCycleDelay`, `setRoomPalette` und
`setRoomRGBIntensity` relevante Palettenfunktionen. Ein statisches
KI-generiertes Bild wird dadurch jedoch nicht von selbst zu einer guten
Cycle-Animation. Zunächst müssen passende Farbindex-Muster und reservierte
Palettenbereiche **gezielt konstruiert** werden. Geplante Tests: disjunkte
Farbindexbereiche, unveränderte UI-/Figurenfarben, reproduzierbare
Animationsschritte, sichtbare Bildunterschiede im echten ScummVM.

`palette_animation.py` implementiert dafür bereits eine **reine Vorschau**:
`PaletteCycle` beschreibt Bereich und Tick-Intervall, `palette_at_tick` liefert
aus der Originalpalette ein deterministisches Ergebnis. Überlappungen und
Zugriffe auf explizit geschützte Farbindizes werden abgewiesen.

Der SCUMM-v6-Exporter übersetzt `RoomAsset.palette_cycles` nun zusätzlich
in ScummC-Deklarationen `cycle NAME = {delay, flags, start, end};`. Das ist
die echte CYCL-Ressource, keine periodische Folge von neu generierten BMPs.
Flags 2 bedeutet Rückwärtsrotation. Das optionale Testspiel aus
`python -m adventure_studio.palette_demo examples/mini_story.json BUILD_DIR`
verwendet vier reservierte blaue Palettenfarben und unveränderte Pixelindices
im Wasserbecken. `scumm_palette_probe.py` prüft im CI-Bildschirmfoto, dass
ein Wasserpixel mindestens zwei Rampenfarben annimmt, während der Himmel
unverändert bleibt. Erst ein erfolgreicher ScummVM-Lauf bestätigt die
Laufzeitkompatibilität; bis dahin ist diese Stufe experimentell.

## Schrittweise Einführung

1. Offline-Fixtures und bisherige Generatoren unverändert weiterverwenden.
2. Bestehende Bildquellen über die Provider-Grenze schrittweise anbinden.
3. Vom Nutzer gelieferte ComfyUI-Workflows analysieren und einen konkreten
   lokalen/gehosteten Adapter mit Timeouts und Fehlerbehandlung bauen.
4. Palettenanimation als eigenen deklarativen Asset-Typ einführen, nach
   Browser-Vorschau und anschließend echtem SCUMM-Laufzeittest.

Die opt-in-Wasserprobe ist in stock ScummVM erfolgreich gelaufen (CI
#42047861523 und #42048814497): vier Wasserfarben wechselten, der Himmel
blieb unverändert. Das bestätigt diesen begrenzten CYCL-Anwendungsfall,
nicht automatisch weitere Paletteneffekte oder DOS-Interpreter.

SCUMM-Kompatibilität und Ausführung in DOS bleiben separat zu prüfende
Gates; ein erfolgreicher ComfyUI-Aufruf ist kein Spielbarkeitsnachweis.
