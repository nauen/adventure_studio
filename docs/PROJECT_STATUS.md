# Adventure Studio – aktiver Projektstatus und Chat-Übergabe

**Stand: 30.11.2026.** Einziger aktiver Arbeitsstand. Zuerst
[Roadmap](roadmap.md), [Produktvision](PRODUCT_VISION.md),
[Funktionsmatrix](SCUMM_V6_CAPABILITIES.md) und [AGENTS](../AGENTS.md)
lesen. Live-GitHub-Status auf aktuellem Head prüfen, nicht historische
Paketnummern aus einem alten Chat übernehmen.

## Jetzt – Konsolidierung O05/O06; Roadmap-Punkt 5

Keine parallelen Feature-Pakete. Die native Inventarübergabe ist integriert;
Main-Core und Dokumentationskonsolidierung abschließen, bevor ein neues Paket beginnt.

### Erledigt

- [#400](https://github.com/nauen/adventure_studio/pull/400) squash-gemergt als [2967483](https://github.com/nauen/adventure_studio/commit/2967483355b0f8ea58be1e8a794391cd4da9693a); [#399](https://github.com/nauen/adventure_studio/issues/399) automatisch completed geschlossen. Live 0 offene PRs/Issues nach Merge.
- Optionales validiertes `UseRule.consume_item` (default false), Studio-Aktivierung/Reset, Projekt-JSON-v1 und Story-Sync mit Ablehnung veralteter Bindungen. Nativer Owner-Guard und vorhandenes `setObjectOwner(..., 0)`; reversible Walkbox-Gates dürfen ihren Use-Gegenstand nicht verbrauchen. Keine Zusatzruntime.
- Finaler Head `42d5fc12`: [Core](https://github.com/nauen/adventure_studio/actions/runs/46484040642) 554 Tests grün, inklusive 0/1/2/N und ungültiger Bindungen; [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46484096084) alle acht relevanten Jobs erfolgreich, Language/Font planmäßig übersprungen.
- [Chrome-Authoring](https://github.com/nauen/adventure_studio/actions/runs/46484096084/artifacts/15409843024): Use-Verbrauch auswählen, speichern, neu laden, Story-Sync und Reset. [Stock-ScummVM-Report](https://github.com/nauen/adventure_studio/actions/runs/46484096084/artifacts/15408318409): Key/Badge-Pixel nach falschem Use 240/240, nach erfolgreichem Use 240/0, nach Raumrückkehr und erneutem falschen Use 240/0; Ziel erreicht, beide Türen offen und alle sieben Rückkehrprüfungen erfolgreich (Harbor→Cellar→Archive→Cellar→Harbor).
- O05/O06 bleiben Teilfähigkeiten: kein separates Give-Verb, kein Transfer in Actor-Inventare, kein Savegame-Reload-Nachweis. Browser- und Native-Probe authorieren getrennte Projekte über denselben produktiven Helfer; kein Export exakt derselben Browser-Datei behauptet.
- Vorherige A01/A02/A10-, R04- und weitere Nachweise bleiben im [Status vor #400](https://github.com/nauen/adventure_studio/blob/0e881aa9ee1f40aa260aa7e2f418813c96332378/docs/PROJECT_STATUS.md) erhalten. #378 bleibt historisch zurückgestellt, nicht reaktivieren.

### Offen

- Main-Core nach #400 sowie Core nach dieser Dokumentationskonsolidierung live prüfen. Keine vollständige O05/O06- oder Roadmap-Punkt-5-Abdeckung behaupten.

### Blocker

[Main-Core nach #400](https://github.com/nauen/adventure_studio/actions/runs/46504713221) gestartet; vor neuem Feature-Paket aktuellen Main-Head und dessen CI prüfen.

### Danach

Roadmap-Punkt 5: reguläres Authoring vorhandener Inventar-Kombinationsrezepte
(O07) gegen den nativen Export und bestehende Gameplay-Nachweise abgleichen.
Nur einen tatsächlich fehlenden, für das Referenzadventure nötigen
Autoren-/Spielerpfad als Folgepaket öffnen; keine zusätzliche Kombinationsprobe
ohne konkreten Produktblocker.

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
