# Adventure Studio – aktiver Projektstatus und Chat-Übergabe

**Stand: 29.11.2026.** Einziger aktiver Arbeitsstand. Zuerst
[Roadmap](roadmap.md), [Produktvision](PRODUCT_VISION.md),
[Funktionsmatrix](SCUMM_V6_CAPABILITIES.md) und [AGENTS](../AGENTS.md)
lesen. Live-GitHub-Status auf aktuellem Head prüfen, nicht historische
Paketnummern aus einem alten Chat übernehmen.

## Jetzt – R04 freie Raumverbindungen (#392)

R04: **Raumverbindungen im Studio anlegen, ändern und löschen.**
Die integrierten Ankunftskoordinaten aus #389 sind abgeschlossen.
Auf main kann der native Compiler bereits ein `RoomHotspot.exit_destination`
in einen Raumwechsel übersetzen; Studio kann bisher nur vorhandene
Ausgänge positionieren. Story erzeugt einen linearen Rätselpfad mit
automatischen Rückausgängen. Konkrete Lücke: eine zusätzliche frei
authorierte Raumverbindung unabhängig von diesen automatisch erzeugten
Rätseltüren im regulären Studio-Projekt dauerhaft bearbeiten.

### Erledigt

- [#389](https://github.com/nauen/adventure_studio/pull/389) squash-gemergt
  als [3cf97a2](https://github.com/nauen/adventure_studio/commit/3cf97a28d5823f8da4c71214eee6f3e963ad6348);
  [#388](https://github.com/nauen/adventure_studio/issues/388) completed geschlossen.
  [Core](https://github.com/nauen/adventure_studio/actions/runs/46286184508),
  [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46286190009)
  (10/10) und [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46299535496) grün.
- [Native Ankunfts-/Rückwegevidenz](https://github.com/nauen/adventure_studio/actions/runs/46286190009/artifacts/15320955467):
  Welt-X 397,5/398 statt 400 und 438,5 statt 440; Standard-Eintritt
  Bildschirm-X 309 statt 312, Y innerhalb der unveränderten Toleranzen;
  alle sechs Rückkehr-Zustandsprüfungen grün.
  [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46286190009/artifacts/15320169450)
  bestätigt den Raum-Authoring-Workflow. R04 bleibt V (Teil).
- Repo-Hygiene: nach #389 0 offene PRs, 0 offene Issues verifiziert;
  #378 bleibt als separates nicht integriertes R06-Paket zurückgestellt.
  Historische Befunde und Testkorrekturen sind im PR erhalten.
- Vorherige #383/#384/#386 integriert, #390 konsolidierte Roadmap/AGENTS.

### Offen

- [#392](https://github.com/nauen/adventure_studio/issues/392): Dekorationsobjekte
  als freie Ausgänge verbinden, Ziel ändern und Verbindung entfernen.
  Modellmarker, JSON-v1, Studio, Sync und bestehender SCUMM-Export umgesetzt;
  Core-, Chrome- und native Hin-/Rückweg-/Änderungs-/Löschabnahme ausstehend.
- Bestehenden Hotspot-/Exit-Compiler und Story-Sync nutzen; Modell,
  Studio, Persistenz, Validierung, native Hin-/Rückweg- und
  Änderungs-/Löschevidenz in einem Paket.
- Erst vollständig grüne Pflicht-CI, dann Squash-Merge und Konsolidierung.

### Blocker

[#391](https://github.com/nauen/adventure_studio/pull/391) integriert;
[Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46302733490) grün.
Neue vollständige Pflicht-CI für #392 erforderlich.

### Danach

Nach der R04-Raumverbindungsabnahme die nächste tatsächlich fehlende
Figuren-Autorenfunktion für das reguläre Referenzadventure bestimmen
(Actor platzieren, Costume und benötigte Bewegung/Interaktion prüfen);
keine isolierten Komfortproben. Allgemeine Script-Lifetime bei Raumwechsel
bleibt nur bei konkretem Bedarf Teil der R04-Abnahme.

## Zuletzt integrierte Teilnachweise

- **Integriert:** R01 [#383](https://github.com/nauen/adventure_studio/pull/383) integriert ([d61b065](https://github.com/nauen/adventure_studio/commit/d61b065ede3c6d30cef21b4f6c94fc64d6234d88)); [Core](https://github.com/nauen/adventure_studio/actions/runs/46126605994), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46126610242), [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46136138257) grün; [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/46126610242/artifacts/15256301668) sechs RGB-Messungen mit max. 5 Abweichung bei Toleranz 8, [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46126610242/artifacts/15256501215) Import/Speichern/Reload/Sync grün.
- **Integriert:** R01/R03 [#384](https://github.com/nauen/adventure_studio/pull/384), Merge [`99fd276`](https://github.com/nauen/adventure_studio/commit/99fd27616910e32ae2ffe146dc8d73a3b3fed1ae), finaler Head `10d6776`: [Core](https://github.com/nauen/adventure_studio/actions/runs/46147196013), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46147199272), [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46158049856) grün. [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46147199272/artifacts/15264253049) Import/Reload/Sync 640×200 und 960×200; [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/46147199272/artifacts/15264142721) sechs RGB-Messungen X=680–920, max. Kanalabweichung 5 bei Toleranz 8. Bestehende Weltkoordinaten, Walkboxes, andere Räume und Masken erhalten; neue Maskenspalten transparent. Native Evidenz belegt statisches Rendering der erweiterten Raumkante, nicht sämtliche Breiten oder dynamische Bewegung dort.
- **Integriert:** R04 [#386](https://github.com/nauen/adventure_studio/pull/386), Merge [`d73b887`](https://github.com/nauen/adventure_studio/commit/d73b887efe093f9b525a7f3397990857bc216007), finaler Head `56c5a18`: [Core](https://github.com/nauen/adventure_studio/actions/runs/46192637965), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46192642061), [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46202103883) grün. Individuelle Position vorhandener Hin-/Rückausgänge persistent über Studio/JSON-v1/Story-Sync und bestehenden ScummC-Writer. [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46192642061/artifacts/15282533995); [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/46192642061/artifacts/15282233096) Harbor→Cellar→Archive→Cellar→Harbor, beide Türen geöffnet und alle sechs Rückkehr-Zustandsprüfungen grün. Vier gemessene Ausgangsbildmittelpunkte Y=360, Back3 X=512; übrige X-Weltpositionen durch Export/Roundtrip und erfolgreiche Interaktionen belegt, nicht unabhängig aus Kamerapixeln rekonstruiert. R04 bleibt V (Teil).
- R07 IM01–03/ZP01–04 integriert (#348, #363–#366); R06/R08/R09
  vorhandene Teilfähigkeiten einschließlich Z-Masken, konkavem Korridor
  und reversiblen Gates verwenden. ZP05+ fail-closed.
- #374 integriert Produktcode #338–#343; nur tatsächlich belegte
  native Teilfähigkeiten als V führen. NPC-Komfort nach #190 beendet.

## Historie – keine aktiven Aufträge

[Projektchronik](PROJECT_HISTORY.md) ·
[vollständiger Status vor der Bereinigung](https://github.com/nauen/adventure_studio/blob/6420a8072a4810349de8d2b7ab456c37e4b74c02/docs/PROJECT_STATUS.md) ·
[Roadmap-Archiv](roadmap-history.md).
Historische CI- und PR-Informationen sind Belege, keine Live-Zustände.
