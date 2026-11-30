# Adventure Studio – aktiver Projektstatus und Chat-Übergabe

**Stand: 30.11.2026.** Einziger aktiver Arbeitsstand. Zuerst
[Roadmap](roadmap.md), [Produktvision](PRODUCT_VISION.md),
[Funktionsmatrix](SCUMM_V6_CAPABILITIES.md) und [AGENTS](../AGENTS.md)
lesen. Live-GitHub-Status auf aktuellem Head prüfen, nicht historische
Paketnummern aus einem alten Chat übernehmen.

## Jetzt – O05/O06: native Inventarübergabe (#399)

Keine parallelen Feature-Pakete. NPC-Talk ist integriert; die nächste
konkrete Produktlücke liegt in Inventarübergaben (O05/O06).

### Erledigt

- [#398](https://github.com/nauen/adventure_studio/pull/398) squash-gemergt als [cc52d7c](https://github.com/nauen/adventure_studio/commit/cc52d7c696ee9f36a0400a99c2d5168cb7cce43c); #397 completed geschlossen. Live 0 offene PRs/Issues nach Merge.
- Eigenes NPC-COST als natives Talk-Ziel: optionales validiertes `ActorAsset.talk_hotspot`, Studio-Auswahl und -Reset, Projekt-JSON-v1 und Story-Sync; native ScummC-`actorObject`-Zuordnung, alter Platzhalter unsichtbar und unanklickbar. Modelltests für 0/1/2/N und ungültige/doppelte Zuordnungen.
- Finaler Head `747e67c`: [Core](https://github.com/nauen/adventure_studio/actions/runs/46441905458) und [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46441918628) (alle zehn Jobs) grün. [NPC-Talk-Report und Screenshots](https://github.com/nauen/adventure_studio/actions/runs/46441918628/artifacts/15390287016): 1624 NPC-Pixel am Klick (621,336), alter Platzhalter 0, alter Klick 0 Antwortpixel, sichtbarer NPC-Klick 1056, nach Antwort 0. [Dialog-Gesture](https://github.com/nauen/adventure_studio/actions/runs/46441918628/artifacts/15389872245) und [zwei Posen](https://github.com/nauen/adventure_studio/actions/runs/46441918628/artifacts/15390336722) nach Korrektur des Sprechtext-Messbereichs grün; Chrome-Vorlagen-CRUD ebenfalls grün. Keine vollständige A10-Abdeckung, kein separat durchgeklickter Browser-Bindungsworkflow oder nativer Mehr-NPC-Bindungsnachweis behauptet.
- [#396](https://github.com/nauen/adventure_studio/pull/396) eigene Ego-Costume integriert (46204b7), #395 geschlossen; [native Evidenz](https://github.com/nauen/adventure_studio/actions/runs/46380150081/artifacts/15359065644). #393 freie Raumverbindungen und #389 Eintrittspositionen integriert. #378 bleibt als historisches Gesamtpaket zurückgestellt, nicht reaktivieren.
- Details der Fehlerursachen, früheren Nachweise und Grenzen im [unveränderlichen Status vor #398-Merge](https://github.com/nauen/adventure_studio/blob/747e67cecd8b15705ec20d9ddd32ba9c2d7bb14d/docs/PROJECT_STATUS.md).

### Offen

- [#399](https://github.com/nauen/adventure_studio/issues/399): optionales `UseRule.consume_item`, standardmäßig false. Studio-Auswahl eines bestehenden Use-Ziels, Aktivierung/Reset, JSON-v1, Studio-Reload und Story-Sync; veraltete Bindungen werden abgelehnt. Nativer Owner-Guard und `setObjectOwner(..., 0)` wie bei Kombinationen, keine Zusatzruntime. Reversible Walkbox-Gates dürfen ihren Use-Gegenstand nicht verbrauchen. Keine neue Give-Verb-/Actor-Inventaroberfläche; Verbrauch an bestehender Use-Regel.
- Abnahme des Folgepakets: regulär authoriert, gespeichert, neu geladen, exportiert; im stock ScummVM Gegenstand aufnehmen, übergeben, gezielt verschwinden lassen, anderer Gegenstand bleibt, erneute/ungültige Übergabe ohne unbeabsichtigte Änderung; Rückkehr in Raum mit erhaltenem Zustand. 0/1/2/N im Modell prüfen, keine künstliche Fixture-Grenze als Modellgrenze. Nicht Teil dieses Pakets: frei konfigurierbare Actor-Inventaroberflächen oder allgemeines Rätsel-/Zustandsgraph-System.

### Blocker

[Main-Core nach #398](https://github.com/nauen/adventure_studio/actions/runs/46466302618) und [Konsolidierung](https://github.com/nauen/adventure_studio/actions/runs/46469893212) grün. Neue Pflicht-CI und ScummVM-Gameplay für #399 ausstehend; erst danach Matrix aktualisieren und mergen.

### Danach

#399 vollständig abnehmen, bei grünen Pflichtgates integrieren und
konsolidieren; anschließend verbleibende konkrete Inventar-Produktblocker prüfen.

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
