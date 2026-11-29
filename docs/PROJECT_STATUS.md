# Adventure Studio – aktiver Projektstatus und Chat-Übergabe

**Stand: 29.11.2026.** Einziger aktiver Arbeitsstand. Zuerst
[Roadmap](roadmap.md), [Produktvision](PRODUCT_VISION.md),
[Funktionsmatrix](SCUMM_V6_CAPABILITIES.md) und [AGENTS](../AGENTS.md)
lesen. Live-GitHub-Status auf aktuellem Head prüfen, nicht historische
Paketnummern aus einem alten Chat übernehmen.

## Jetzt – genau ein Featurepaket

R04 – [Issue #388](https://github.com/nauen/adventure_studio/issues/388) /
[PR #389](https://github.com/nauen/adventure_studio/pull/389): pro vorhandenem Ausgang
optionale Ego-Ankunftskoordinaten im Zielraum authorieren. Standard-Entry
bleibt ohne Konfiguration unverändert. Ziel: verschiedene Eintrittspunkte
in Cellar auf dem Hin- und Rückweg Harbor → Cellar → Archive → Cellar → Harbor.

### Erledigt

- Auf main integriert: #383/#384 (eigene PNG-Hintergründe und horizontale
  Erweiterung), #386 (individuelle Ausgangspositionen). Nachweise unten.
- Auf #389, Head `08c5b12`: Modell, Zielraumvalidierung, JSON-v1,
  Story-Sync, Studio-Eingabe und produktiver ScummC-Export implementiert;
  noch nicht auf main. [Core-Push](https://github.com/nauen/adventure_studio/actions/runs/46258556622) grün.
- Dokumentationsbereinigung #390 auf main integriert (`0f550d1`); die
  Roadmap und AGENTS-Regeln bleiben auf dem Feature-Branch erhalten.
- Repo-Hygiene am 29.11.: 36 Alt-PRs geschlossen (6 durch #374 integriert,
  3 in #378 konsolidiert, übrige ersetzt/zurückgestellt); 10 Issues
  abgeschlossen, 6 zurückgestellt. Branches/Nachweise erhalten.
  [#378](https://github.com/nauen/adventure_studio/pull/378) nicht integriert, Native-Story rot;
  bei späterem Inventar-/Rätselbedarf vorhandenen Code auf main-Basis prüfen.

### Offen

- Korrigierte native Ankunftsmessung auf finalem Head prüfen:
  beide unterschiedlichen Zielpositionen und unveränderten Default-Eintritt
  unmittelbar nach Ankunft, vollständige Story einschließlich Rückweg
  und Zustandserhalt. Keine Grenzlockerung.
- Browser-Abnahme und sämtliche Pflichtgates auf dem finalen Head prüfen.
- #389 nur grün/mergeable squash-mergen, #388 nach Abnahme schließen,
  Main-Core prüfen und R04-Matrixzeile mit tatsächlicher Evidenz aktualisieren.
- Repo-Hygiene nach Integration erneut anhand vollständiger Listen prüfen.

### Blocker

[Run 46275291981](https://github.com/nauen/adventure_studio/actions/runs/46275291981)
auf `fa27c3e` vollständig beendet: Core und 9/10 Integrationsjobs grün,
inklusive Story, Studio und korrigierter R06-Rendezvous-Release-Prüfung.
R04-Nachweis im [vorherigen Messbericht](https://github.com/nauen/adventure_studio/actions/runs/46270649866/artifacts/15314282409):
Soll-Welt-X 400 → 398 und 440 → 438,5, Default Bildschirm-X 312 → 309,
Y innerhalb unveränderter Toleranzen, alle sechs Rückkehrchecks grün.
[Chrome Raum-Authoring](https://github.com/nauen/adventure_studio/actions/runs/46270649866/artifacts/15314680690)
und [Sprite-Timeline](https://github.com/nauen/adventure_studio/actions/runs/46270649866/artifacts/15314771204)
grün. Noch nicht integriert.
[Geometry-Job](https://github.com/nauen/adventure_studio/actions/runs/46275291981/job/141385087845)
rot bei native transferred Actor animation. [Fehlerartefakt](https://github.com/nauen/adventure_studio/actions/runs/46275291981/artifacts/15320037508)
und [grüner Vorgänger](https://github.com/nauen/adventure_studio/actions/runs/46260463457/artifacts/15313686641):
Projekt-JSON und tentacle.000/.001 der masked-Variante SHA256-identisch.
90 Action-Frames rot: 7 idle, 51 rechts, 32 links; grün: 8 idle und
31 abwechselnde Posegruppen. Roter Lauf beobachtet nur einen Wechsel
in ca. 12s. Ursache der langsameren nativen Animationsfortschaltung
nicht abschließend geklärt. Test beobachtet nach mindestens 90 Frames
bei fehlendem Zyklus bis zu 35s ab Capture-Start weiter; gleicher
Pose-/Wechselnachweis, Zeitstempel und Negativtest. Kein Produktcode
oder Abnahmekriterium geändert. Neue vollständige Pflicht-CI erforderlich.

### Danach

Nach #389-Abnahme die konkrete R04-Autorenfähigkeit **Raumverbindungen im
Studio anlegen, ändern und löschen** auf main und im regulären
Referenzadventure prüfen (nicht nur vorhandene Ausgänge positionieren).
Wenn eine benötigte Lücke besteht, genau diese Modell → Authoring →
Export → native Hin-/Rückweg-Evidenz abarbeiten. Ist die Funktion bereits
nutzbar und belegt, keine Doppelimplementierung: nächste tatsächlich
fehlende Nutzerfunktion gemäß der Roadmap benennen. Erst nach Abschluss
dieser Raum-/Übergangsbedarfe zu Figuren, Inventar und Rätseln übergehen.
Kein neues Featurepaket bei offenem Pflichtgate.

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
