# Adventure Studio – aktiver Projektstatus und Chat-Übergabe

**Stand: 30.11.2026.** Einziger aktiver Arbeitsstand. Zuerst
[Roadmap](roadmap.md), [Produktvision](PRODUCT_VISION.md),
[Funktionsmatrix](SCUMM_V6_CAPABILITIES.md) und [AGENTS](../AGENTS.md)
lesen. Live-GitHub-Status auf aktuellem Head prüfen, nicht historische
Paketnummern aus einem alten Chat übernehmen.

## Jetzt – CI-Durchlaufzeit reduzieren (#401)

Ein vom Nutzer vorgezogenes Entwicklungsblocker-Paket, keine parallele Produktarbeit.
Die Produktreihenfolge bleibt unverändert.

### Erledigt

- O05/O06 [#400](https://github.com/nauen/adventure_studio/pull/400) integriert und konsolidiert; [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46504930222) grün. Native Evidenz und Grenzen im [Status vor CI-Paket](https://github.com/nauen/adventure_studio/blob/d8011cf69c88508e4cce158bf53969b081b52796/docs/PROJECT_STATUS.md).
- [Laufzeitbefund](https://github.com/nauen/adventure_studio/actions/runs/46484096084): Geometry 111,3 min, Studio 29,3 min; Core 3,4 min. 41 Geometry-Proben mit Artefaktpaaren in sechs unabhängige Gruppen, Chrome in drei Gruppen; keine Gameplay-Assertion gestrichen. Konservative Scope-Auswahl und aggregiertes Merge-Gate; Vollprüfung bei unklaren/gemeinsamen Pfaden, nachts und vor Releases.

### Offen

- Vollständige Pflicht-CI auf finalem Head der CI-Änderung; neue Gruppierungen und Artefakte live prüfen. Zielzeiten sind Schätzungen, keine bereits gemessene Verbesserung.
- Bei grünen Gates squash-mergen und nur fehlende Abschlussinformationen konsolidieren.

### Blocker

CI-Paket #401 vor weiterer Produktarbeit abschließen. [Core](https://github.com/nauen/adventure_studio/actions/runs/46507107367) am früheren Head rot wegen alter Matrixstruktur-Erwartungen; [Native-CI](https://github.com/nauen/adventure_studio/actions/runs/46507113425) meldete fehlenden synchronisierten ZP01-Kontrollnachweis. Wiederholung am Head a92b4a9: [native Artefakte](https://github.com/nauen/adventure_studio/actions/runs/46509308875/artifacts/15422132084) belegen 7,306 s bis zum sichtbaren Raum im transparenten Spiel gegenüber ca. 1,12 s in den Kontrollen. Zeitvergleich an den ersten beobachteten Raum ausgerichtet; Offline-Auswertung der alten Screenshots findet gültige Vergleiche für alle vier Ebenen, native CI-Abnahme des Fixes noch offen. Pixel- und Abgleichgrenzen unverändert. Keine Feature-Arbeit parallel.

### Danach

Nutzerentscheidung 30.11.2026: [drei Referenzadventures](REFERENCE_ADVENTURES.md)
steuern die Produktarbeit. Nach grüner CI zuerst **LH01–LH05 – Das Geheimnis
des Leuchtturms**: bestehende Studio-Projekte, Authoring, Export und Gameplay
gegen die fünf Akzeptanzpfade abgleichen; den ersten tatsächlich fehlenden
Schritt RED → GREEN → gegebenenfalls REFACTOR schließen. O07 gehört zu LH02,
aber nicht automatisch als Neuentwicklung. Keine isolierten Proben oder
parallelen Spiele. PF/ST-Anforderungen begrenzen Sonderimplementierungen.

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
