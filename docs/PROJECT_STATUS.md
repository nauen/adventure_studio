# Adventure Studio – aktiver Projektstatus und Chat-Übergabe

**Stand: 30.11.2026.** Einziger aktiver Arbeitsstand. Zuerst
[Roadmap](roadmap.md), [Produktvision](PRODUCT_VISION.md),
[Funktionsmatrix](SCUMM_V6_CAPABILITIES.md) und [AGENTS](../AGENTS.md)
lesen. Live-GitHub-Status auf aktuellem Head prüfen, nicht historische
Paketnummern aus einem alten Chat übernehmen.

## Jetzt – nächste Produktlücke A01/A02/A04: eigene Spielfigur (Ego)

Roadmap-Punkt 4: Spielfiguren und NPCs. Auf main sind PNG-Costume-Import,
Actor-Anlage, Position/Richtung, Costume-Zuweisung und native
Walk-/Wait-/Animationsschritte bereits vorhanden. Der Spieler selbst
bleibt jedoch an die Road-Bootstrap-Figur gebunden:
`scumm_bootstrap.inject_actor_bindings` deklariert
`cost egoCost = "devil.cost";` und reserviert `hero`;
`scumm_toolchain` kompiliert nur Costumes der zusätzlich angelegten
Actors. `GameDocument` und Studio bieten keine eigene Ego-Costume-Auswahl.
Das Referenzadventure benötigt eine selbst gestaltete spielbare Hauptfigur,
nicht bloß zusätzliche NPCs.

### Erledigt

- [#393](https://github.com/nauen/adventure_studio/pull/393) squash-gemergt
  als [aec5ebb](https://github.com/nauen/adventure_studio/commit/aec5ebb0c8cc677d221faf006b214f1baea61c29);
  [#392](https://github.com/nauen/adventure_studio/issues/392) completed geschlossen.
  [Core](https://github.com/nauen/adventure_studio/actions/runs/46304744169),
  [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46304749042)
  (8 erfolgreich, Font/Language bedingt übersprungen) und
  [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46317041746) grün.
- [Native Raumverbindungen](https://github.com/nauen/adventure_studio/actions/runs/46304749042/artifacts/15327772583):
  Harbor → Cellar → Harbor, Zieländerung Harbor → Archive,
  Entfernen: Klick verbleibt in Harbor. Gemessene Raumfarben
  (16,165,106), (65,129,189), (123,68,180), (65,129,189)
  innerhalb Toleranz 8; native_free_connections_verified=true.
  [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46304749042/artifacts/15327965249):
  Anlegen, Ändern, Entfernen und persistente Story-Sync-Zuordnung.
  Generierte Rätseltüren unverändert; R04 weiterhin V (Teil).
- [#389](https://github.com/nauen/adventure_studio/pull/389) integriert
  (3cf97a2), #388 completed geschlossen.
  [Core](https://github.com/nauen/adventure_studio/actions/runs/46286184508),
  [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46286190009),
  [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46299535496)
  grün. [Native Ankunftsevidenz](https://github.com/nauen/adventure_studio/actions/runs/46286190009/artifacts/15320955467):
  Welt-X 397,5/398 statt 400 und 438,5 statt 440, Default 309 statt 312
  Bildschirm-X; alle sechs Rückkehrchecks grün.
  [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46286190009/artifacts/15320169450).
- #391 konsolidiert vorherige Ankunftsevidenz; #390 Roadmap/AGENTS.
  Nach #393 0 offene PRs, 0 offene Issues verifiziert.
  #378 bleibt als separates nicht integriertes R06-Paket zurückgestellt.

### Offen

- Eigene importierte Costume als Spieler-Costume auswählen, ändern und
  zurücksetzen; vorhandenen Ego/VAR_EGO und Raumwechsel-/Inventarlogik
  beibehalten. Keine zweite Spieler-Actor-Architektur.
- Bestehenden COST-Compiler und Bootstrap-Adapter nutzen. Native
  Animations-/Richtungsvoraussetzungen vor Implementierung anhand
  Referenz und bestehender Tests klären; fehlende erforderliche Animation
  nicht stillschweigend ersetzen. JSON-v1 abwärtskompatibel, Story-Sync,
  Studio-Speichern/Laden, Default unverändert.
- Native Abnahme: sichtbare eigene Spielfigur beim normalen Spielerklick
  und Raumwechsel, vorhandene NPCs und Rätsel unverändert; relevante
  Core/Chrome/Native-Gates vollständig grün vor Squash.

### Blocker

[#394](https://github.com/nauen/adventure_studio/pull/394) integriert;
[Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46320203010) grün.
[#396](https://github.com/nauen/adventure_studio/pull/396):
Persistenzfix 55741ec, [Core](https://github.com/nauen/adventure_studio/actions/runs/46332885577)
und Studio/Chrome grün. [Native Story](https://github.com/nauen/adventure_studio/actions/runs/46332892618)
scheiterte mit 0 sichtbaren Costume-Pixeln: ScummC-Animationsnummern
4/8/12/16/20 stimmen nicht mit den nativen Ego-Defaultrollen 1/2/3/4/5
überein. Bootstrap bindet nun die nativen Init-/Walk-/Stand-/Talk-Rollen
vor COST-Zuweisung an die tatsächlich exportierten Nummern; implizite
Standardnummern und explizite NPC-Aktionen bleiben erhalten.
[Native Artefakt](https://github.com/nauen/adventure_studio/actions/runs/46345418197/artifacts/15344127764):
Spieler nach Laufklick X=411, nach Raumwechsel X=311,5 sichtbar;
Startposition durch Boxkorrektur falsch. Entry setzt Boxmodus nun vor
putActorAt. Chrome-Reload: keine leeren Dateiladeevents und keine doppelte
programmgesteuerte Objektauswahl. Reziproke Geometry-Aufnahme: PNG-Konvertierung
während kurzer Fokuswechsel aufschieben (rote Aufnahmelücke 4,483–4,649 s,
grüner Rückwechsel bei 4,552 s); Prüfschwellen unverändert.
[Native Story](https://github.com/nauen/adventure_studio/actions/runs/46350092830/job/141621417185)
auf `a7d656f` grün; [Ego-Gameplay](https://github.com/nauen/adventure_studio/actions/runs/46350092830/artifacts/15346296627):
`native_player_costume_verified=true`, Harbor Start 1536 Pixel/X=311,5,
Laufklick 1356/X=411, Cellar 1536/X=311,5. [Core-Push](https://github.com/nauen/adventure_studio/actions/runs/46350087215) grün.
[Actors](https://github.com/nauen/adventure_studio/actions/runs/46350092830/job/141621417198)
rot durch zu kurzen Costume-Messbereich; [Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/46350092830/artifacts/15345633271)
zeigt 1536 zusammenhängende schwarze Costume-Pixel außerhalb des alten Crops.
Crop-Höhe 75 → 140 korrigiert (0 → 1552 gemessene Pixel,
Mindestwert 1200 unverändert). [Studio/Chrome](https://github.com/nauen/adventure_studio/actions/runs/46350092830/job/141621417217) grün.
[Geometry](https://github.com/nauen/adventure_studio/actions/runs/46350092830/job/141621417234)
rot im Retarget-Probe beim erneuten Rendezvous-Nachweis. Aus den echten
[Frames](https://github.com/nauen/adventure_studio/actions/runs/46350092830/artifacts/15347641321)
rekonstruiert: A bei X=530/522/484/452/396/395, Kamera X=400 beim Lauf.
Zwischen 10,378 und 10,613 s fehlen Zwischenaufnahmen (56px > 55px);
verwertbarer Anmarsch nur 78 statt mindestens 90px. Beide Actors treffen
sich sichtbar bei X=395. Retarget-Capture nutzt nun wie Meeting-Release
480 Frames bei 20ms statt 300 bei 70ms; keine Prüfschwelle geändert.
Auf `479db94` [Core](https://github.com/nauen/adventure_studio/actions/runs/46355693788),
Story, Costume-Playback und COUNT-Gameplay grün. [Actors](https://github.com/nauen/adventure_studio/actions/runs/46355699602/job/141639227110)
rot beim VOC-Effekt. [Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/46355699602/artifacts/15348467302):
2.211.840 PCM-Bytes, ausschließlich Nullbytes; exportierter Key/Close-Code
enthält startSound/delaySeconds/stopSound einschließlich Escape-Override.
Schlüssel-Screen-X vor/nach Klick 674–701 bzw. 466–493, Cursor am Door,
Verbtext Walk to the door. Der Demo-Eintrittslauf macht den Screenshot-Klick
instabil. Sound-Fixture beginnt am bisherigen Laufziel X540 ohne Demo-Lauf;
alle Sound-/Voice-Varianten verwenden dieselbe Fixture. Audio-Prüfung und
Produktcode unverändert. Native erneute Abnahme erforderlich.
[Geometry](https://github.com/nauen/adventure_studio/actions/runs/46355699602/job/141639227139)
auf `479db94` vollständig grün. Auf `1cee10a` [VOC](https://github.com/nauen/adventure_studio/actions/runs/46370620596/job/141686380988)
weiterhin rot: [neues Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/46370620596/artifacts/15353599861)
zeigt korrekten Key-Lauf und tatsächliches PCM-Signal (11.266 Nichtnullbytes,
Offset 1.646.612–1.658.879, ca. 70 ms bei 44,1 kHz Stereo/16 Bit).
Der feste Escape-Zeitpunkt beendet die gerade gestartete Wiedergabe; die
bisherigen Zeitfenster melden 0 trotz Signal. Probe wartet jetzt begrenzt
auf echte PCM-Aktivität, prüft noch laufenden Sound vor Escape und misst
vor/nach anhand der tatsächlichen Dateioffsets. Schwelle +0,1 unverändert;
alle vier Sound-/Voice-Varianten verwenden denselben Pfad. Native
Bestätigung erforderlich, keine Produktcodeänderung.
[Geometry auf `1cee10a`](https://github.com/nauen/adventure_studio/actions/runs/46370620596/job/141686380986)
rot im eigenständigen Rendezvous-Probe. [Originalframes](https://github.com/nauen/adventure_studio/actions/runs/46370620596/artifacts/15356030809)
mit denselben Pixel-ROIs und Kameraberechnung unabhängig ausgewertet:
beide bei X395, danach A X395/379/323/267/260 und B X395/415/471/527/545
bei 14,970/15,211/15,445/15,670/15,797 s. Je zwei 56px-Sprünge
überschreiten 55px, nur zwei statt drei gültige Rückwegschritte je Actor.
Rendezvous nutzt nun dieselben 480 Frames/20ms wie Meeting-Release und
Retarget; keine Änderung der Prüfschwellen oder Spielchoreographie.
Auf `c69046d` [Actors inkl. VOC](https://github.com/nauen/adventure_studio/actions/runs/46375401482/job/141701687497),
Core, R06 Guard, Story, Studio/Chrome und alle übrigen Jobs außer Geometry
vollständig grün. [Geometry](https://github.com/nauen/adventure_studio/actions/runs/46375401482/job/141701687618)
rot im reziproken A-B-A-Fokus bei abschließendem Kamera-Rückweg.
[Originalframes](https://github.com/nauen/adventure_studio/actions/runs/46375401482/artifacts/15357122012)
mit camera_from_sky-Farbgrenzen ausgewertet: letzte Aufnahme masked
12,356s/X352, transparent 12,772s/X248, wrong-box 12,481s/X320;
alle drei noch im abschließenden Rückschwenk Richtung X160. Das
330-Frame-Budget bei 10ms und verzögerter PNG-Konvertierung endet zu früh.
Nur Framebudget auf bereits unterstützte 480 erhöht; Intervall, frühe
Aufnahmedichte, Choreographie und Prüfschwellen unverändert. Native
Bestätigung erforderlich.
Vollständige Pflicht-CI ausstehend; keine Integration oder weitere
Produktlücke vor Freigabe.

### Danach

Nach eigener Ego-Costume die für das Referenzadventure tatsächlich
fehlende Bewegung/Interaktion der Spielfigur und NPCs bestimmen.
Keine isolierte Actor-Komfortarbeit; erst danach Inventar und Rätsel.
Allgemeine Script-Lifetime bei Raumwechsel bleibt bei konkretem Bedarf
offen, keine vollständige R04-Freigabe behaupten.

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
