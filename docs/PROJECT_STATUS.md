# Adventure Studio – aktiver Projektstatus und Chat-Übergabe

**Stand: 30.11.2026.** Einziger aktiver Arbeitsstand. Zuerst
[Roadmap](roadmap.md), [Produktvision](PRODUCT_VISION.md),
[Funktionsmatrix](SCUMM_V6_CAPABILITIES.md) und [AGENTS](../AGENTS.md)
lesen. Live-GitHub-Status auf aktuellem Head prüfen, nicht historische
Paketnummern aus einem alten Chat übernehmen.

## Jetzt – A01/A02/A04: eigene Spielfigur integriert; Folgepaket konkretisieren

Roadmap-Punkt 4 bleibt maßgeblich. Keine parallelen Feature-Pakete.

### Erledigt

- [#396](https://github.com/nauen/adventure_studio/pull/396) squash-gemergt als [46204b7](https://github.com/nauen/adventure_studio/commit/46204b70cf233fa397e856eed245b043f9282a4a), #395 completed geschlossen. 0 offene PRs/Issues nach Merge.
- Eigene Ego-Costume über Studio/JSON-v1 und Story-Sync auswählen, wechseln und zurücksetzen. Bestehender hero/VAR_EGO, Default-COST und NPC-Bindungen erhalten; native Animationsrollen vor COST-Zuweisung korrekt zugeordnet, Boxmodus vor Eintrittsposition gesetzt.
- Finaler Head `1fa4781`: [Core](https://github.com/nauen/adventure_studio/actions/runs/46380138724), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46380150081) (alle zehn Jobs) und [R06 Guard](https://github.com/nauen/adventure_studio/actions/runs/46380149973) grün. [Ego-Gameplay](https://github.com/nauen/adventure_studio/actions/runs/46380150081/artifacts/15359065644) und [Story-Log](https://github.com/nauen/adventure_studio/actions/runs/46380150081/job/141717099425): `native_player_costume_verified=true`; Start Harbor 1536 Pixel/X311,5, nach Laufklick 1356/X411, Ankunft Cellar 1536/X311,5.
- Native [VOC](https://github.com/nauen/adventure_studio/actions/runs/46380150081/artifacts/15358048279), [Rendezvous](https://github.com/nauen/adventure_studio/actions/runs/46380150081/artifacts/15359967510), [Retarget](https://github.com/nauen/adventure_studio/actions/runs/46380150081/artifacts/15360262729) und [reziproker Fokus](https://github.com/nauen/adventure_studio/actions/runs/46380150081/artifacts/15358913470) erneut grün. Dichte/Länge der Aufnahme und PCM-Einsatz korrigiert; Prüfschwellen unverändert. Kein zusätzlicher Nachweis eines unterbrochenen B-Laufs vor Erreichen des ersten Ziels behauptet.
- [#393](https://github.com/nauen/adventure_studio/pull/393) freie Raumverbindungen integriert (aec5ebb), [native Evidenz](https://github.com/nauen/adventure_studio/actions/runs/46304749042/artifacts/15327772583) und [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46304749042/artifacts/15327965249). #389 Eintrittspositionen integriert (3cf97a2), [native Evidenz](https://github.com/nauen/adventure_studio/actions/runs/46286190009/artifacts/15320955467). #378 bleibt zurückgestellt.
- Detaillierte Ursachen und frühere Nachweise im [unveränderlichen Paketstatus vor Merge](https://github.com/nauen/adventure_studio/blob/1fa47810484231503af3e22aa288de26e6795f1b/docs/PROJECT_STATUS.md).

### Offen

- Konkreter nächster Kandidat innerhalb Punkt 4: sichtbarer Story-NPC und sein Talk-Interaktionsziel müssen zusammengehören. `story_to_scumm._character_dialogue_objects` erzeugt derzeit einen separaten 16×16-Hotspot bei Y110, `speaker_actors` nur für aktive Mehrsprecher/Richtungsfälle bei Y70 mit Standard-DialogueFigure. Vor der Umsetzung bestehende Studio-Actor-/Hotspot-/Story-Sync-Pfade und native Klicksemantik prüfen; bereits vorhandene Costume-Zuweisung nicht neu erfinden.
- Abnahme des Folgepakets: eigener NPC mit persistentem Costume und Position, regulärer Talk-Klick auf die sichtbare Figur löst genau den zugehörigen Story-Dialog aus; anderer NPC/Hotspot und Altprojekte unverändert. 0/1/2/N und native Exportgrenzen prüfen. Keine allgemeine Actor-Komfortarbeit.

### Blocker

Main-Core nach #396: [46398139532](https://github.com/nauen/adventure_studio/actions/runs/46398139532); Live-Status vor Folgepaket prüfen. Keine weitere Produktarbeit vor abgeschlossener Konsolidierung.

### Danach

Konkretes NPC-Talk-Paket nach Prüfung des bestehenden Authoring-/Exportpfads eröffnen. Erst nach dessen Abnahme bei Bedarf weitere konkrete Actor-Lücken, sonst Inventar/Rätsel.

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
