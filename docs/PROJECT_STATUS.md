# Adventure Studio – aktiver Projektstatus und Chat-Übergabe

**Stand: 30.11.2026.** Einziger aktiver Arbeitsstand. Zuerst
[Roadmap](roadmap.md), [Produktvision](PRODUCT_VISION.md),
[Funktionsmatrix](SCUMM_V6_CAPABILITIES.md) und [AGENTS](../AGENTS.md)
lesen. Live-GitHub-Status auf aktuellem Head prüfen, nicht historische
Paketnummern aus einem alten Chat übernehmen.

## Jetzt – A01/A02/A10: sichtbare NPC-Talk-Bindung (#397)

Roadmap-Punkt 4 bleibt maßgeblich. Keine parallelen Feature-Pakete.

### Erledigt

- [#396](https://github.com/nauen/adventure_studio/pull/396) squash-gemergt als [46204b7](https://github.com/nauen/adventure_studio/commit/46204b70cf233fa397e856eed245b043f9282a4a), #395 completed geschlossen. 0 offene PRs/Issues nach Merge.
- Eigene Ego-Costume über Studio/JSON-v1 und Story-Sync auswählen, wechseln und zurücksetzen. Bestehender hero/VAR_EGO, Default-COST und NPC-Bindungen erhalten; native Animationsrollen vor COST-Zuweisung korrekt zugeordnet, Boxmodus vor Eintrittsposition gesetzt.
- Finaler Head `1fa4781`: [Core](https://github.com/nauen/adventure_studio/actions/runs/46380138724), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46380150081) (alle zehn Jobs) und [R06 Guard](https://github.com/nauen/adventure_studio/actions/runs/46380149973) grün. [Ego-Gameplay](https://github.com/nauen/adventure_studio/actions/runs/46380150081/artifacts/15359065644) und [Story-Log](https://github.com/nauen/adventure_studio/actions/runs/46380150081/job/141717099425): `native_player_costume_verified=true`; Start Harbor 1536 Pixel/X311,5, nach Laufklick 1356/X411, Ankunft Cellar 1536/X311,5.
- Native [VOC](https://github.com/nauen/adventure_studio/actions/runs/46380150081/artifacts/15358048279), [Rendezvous](https://github.com/nauen/adventure_studio/actions/runs/46380150081/artifacts/15359967510), [Retarget](https://github.com/nauen/adventure_studio/actions/runs/46380150081/artifacts/15360262729) und [reziproker Fokus](https://github.com/nauen/adventure_studio/actions/runs/46380150081/artifacts/15358913470) erneut grün. Dichte/Länge der Aufnahme und PCM-Einsatz korrigiert; Prüfschwellen unverändert. Kein zusätzlicher Nachweis eines unterbrochenen B-Laufs vor Erreichen des ersten Ziels behauptet.
- [#393](https://github.com/nauen/adventure_studio/pull/393) freie Raumverbindungen integriert (aec5ebb), [native Evidenz](https://github.com/nauen/adventure_studio/actions/runs/46304749042/artifacts/15327772583) und [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46304749042/artifacts/15327965249). #389 Eintrittspositionen integriert (3cf97a2), [native Evidenz](https://github.com/nauen/adventure_studio/actions/runs/46286190009/artifacts/15320955467). #378 bleibt zurückgestellt.
- Detaillierte Ursachen und frühere Nachweise im [unveränderlichen Paketstatus vor Merge](https://github.com/nauen/adventure_studio/blob/1fa47810484231503af3e22aa288de26e6795f1b/docs/PROJECT_STATUS.md).

### Offen

- [#397](https://github.com/nauen/adventure_studio/issues/397): eigener NPC als natives Talk-Ziel. Explizites optionales ActorAsset.talk_hotspot, eindeutige Dialogziele im selben Raum; vorhandene Studio-Actor-/Hotspot-Auswahl und Costume-Authoring, JSON-v1, Studio-Persistenz und Story-Sync.
- Vorhandener ScummC-Road-Bootstrap `mouseWatch` verwendet `getActorAt`; `sentenceHandler` löst `actorObject[objA]` vor `startObject` auf. [ScummC-Referenz](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc). Raum-Entry setzt das Link-Array, blendet den gebundenen Platzhalter per Zustand 0 aus und deaktiviert seine alte Hitbox (Klasse 32, siehe [ScummVM findObject](https://github.com/scummvm/scummvm/blob/master/engines/scumm/object.cpp)); keine eigene Hitbox/Runtime. Ungebundene Altprojekte unverändert.
- Neue native Abnahme nutzt real importierte PNG-Costume, Studio-JSON-Speichern/Reload/Sync und vorhandenen Dialogprobe: Platzhalter nicht sichtbar, Klick auf COST-Farbe an nachgewiesener authorierter Position, passende Antwortobjekte sichtbar und nach Antwort wieder verschwunden. Modelltests mit 0/1/2/N und ungültigen/duplizierten Zielen. Vollständige Pflicht-CI ausstehend; Matrix erst nach tatsächlicher Abnahme aktualisieren.

### Blocker

[Main-Core nach #396](https://github.com/nauen/adventure_studio/actions/runs/46398139532) und [Konsolidierung](https://github.com/nauen/adventure_studio/actions/runs/46398810730) grün. [Core auf 3fc53ca](https://github.com/nauen/adventure_studio/actions/runs/46400322277) rot (549 Tests, ein Fehler: 186 Workflow-Schritte statt 184; neue Probe + Artefakt-Gate im Shard-Guard nachgetragen). [Native Actors](https://github.com/nauen/adventure_studio/actions/runs/46400331579/job/141784897528) rot im neuen Talk-Probe. [Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/46400331579/artifacts/15368959305): Platzhalter und Antworten 0 Pixel, vermeintlicher Actor-Klick (403,307), aber Originalframe zeigt COST-Farbe nur am oberen linken Rand (220 Pixel bei X192–213/Y184–193) und in Ego-Grafik; kein NPC an (215,105). Der [alte Dialog-Gesture-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/46380150081/artifacts/15357943501) zeigt ebenfalls den ersten Actor am oberen Rand, der zweite ist an richtiger Position. Hypothese initiale Boxkorrektur beim Sichtbarwerden: Boxmodus jetzt im gemeinsamen Actor-Bootstrap vor putActorAt passend zu boxlosen Räumen gesetzt, nicht nur für den Probe. Native Bestätigung nötig. Probe isoliert die COST-Farbe räumlich (NPC-Y90, getrennt von Ego am alten Hotspot), fordert mindestens 1200 Farb-Pixel in der authorierten Region, ermittelt daraus den Klick; Negativkontrolle/Antwort-Gates unverändert. [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46400331579/job/141784897545) rot: nach erfolgreichem Löschen zeigt die Vorlage-Auswahl weiterhin Antwort. Zwei konkurrierende Writer (CRUD und native_state.change) sind eine plausible Ursache; allgemeiner Writer entfernt, Auswahl nur noch direkt durch Vorlagen-CRUD und Projektwechsel/Story-Sync aktualisiert. Browser prüft zusätzlich deaktiviertes Anwenden und exportierte leere Vorlagenliste. Native und Browser-Bestätigung ausstehend. Kein Merge vor vollständiger Pflicht-CI.

### Danach

Nach vollständiger NPC-Talk-Abnahme und Konsolidierung prüfen, ob weitere konkrete Actor-Produktblocker bestehen; sonst Inventar/Rätsel. Keine isolierte Actor-Komfortarbeit.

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
