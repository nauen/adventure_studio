# Adventure Studio

Story-first adventure creation, with a strictly data-driven, testable engine.

**Spielerfeedback-Korrekturen (#1093):** [Professor](https://github.com/nauen/adventure_studio/actions/runs/53309161940/artifacts/18471835525), [Station 7](https://github.com/nauen/adventure_studio/actions/runs/53316296562/artifacts/18473667370) und [Sternzeichen](https://github.com/nauen/adventure_studio/actions/runs/53316295800/artifacts/18473579022) sind regulär im Studio bearbeitet und im unveränderten ScummVM abgenommen. [Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/53323603694/artifacts/18477100219) ist ebenfalls vollständig abgenommen. **[Gemeinsame installierbare Distribution mit allen vier korrigierten Spielen (#1093)](https://github.com/nauen/adventure_studio/actions/runs/53329152439/artifacts/18477843835).** Geprüfter privater Start unter Ubuntu und Apple Silicon. [Historische Distribution #1092](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456965947). [Startanleitung](docs/acceptance/CLEAN_WHEEL_START_PLAN.md). Die fünf technischen Produktphasen (13/13 Pflichtabnahmen) und acht grundlegenden normalen Autorenaufgaben bleiben repräsentativ abgenommen.

**Vier gestaltete Adventures ausprobieren:**
[Das Geheimnis des Leuchtturms](examples/lighthouse_chapter/README.md) ·
[Der verschwundene Professor](examples/professor_chapter/README.md) ·
[Notfall auf Station 7](examples/station_chapter/README.md) ·
[Das letzte Sternzeichen](examples/ai_new_adventure/README.md).

Jede Spielseite bezeichnet den aktuellen individuell geprüften Download und das editierbare
Studio-Projekt. Zum Spielen genügt ScummVM; zum Bearbeiten
[Studio im Browser starten](#gradio-studio-erste-lokale-vorschau).
Dies sind gestaltete, spielbare Referenzspiele, keine früheren
Technikdemos. Der erste Nutzer-Spieltest hat die konkreten Korrekturen ausgelöst;
ein erneuter ungeführter Spieltest und die künstlerische Gesamtbewertung
bleiben getrennt von der technischen Abnahme.

**Vom leeren Studio-Projekt zum spielbaren Autorenbeispiel:**
[Die letzte Nachtwache – Autorenweg und aktueller Export](docs/PROJECT_STATUS.md#die-letzte-nachtwache-autorenbeispiel).
Dieses kleinere Beispiel belegt den normalen Autorenweg und ist kein viertes Referenzspiel.
[Die Funkwache – zusammenhängender KI-Entwurf mit Originalgrafik](examples/ai_story_chapter/README.md) zeigt den geprüften Weg vom Vorschlag bis zum gespielten Export. [Das Funkarchiv](examples/story_scene_asset/README.md) erweitert den Weg um einen Studio-Bildauftrag und die freigegebene Original-Raumressource. [Das letzte Sternzeichen](examples/ai_new_adventure/README.md) ist als unabhängiges KI-Projekt mit acht Originalräumen in drei zusammenhängenden Handlungskapiteln mit vertonter Regie und eigenen Kinoeinstellungen, eigenen Rätseln, direkt im Studio entworfenen animierten Figuren, lokalen Stimmen, direkt im Studio vorbereitetem Originalton und spielbarem Export abgenommen.

**Documentation:** [Start here – thematic documentation index](docs/scumm-v6-reference/DOCUMENTATION_INDEX.md)
(German). Find source audits, the room/export contract, the canonical
[SCUMM-v6 capability matrix](docs/SCUMM_V6_CAPABILITIES.md), and the
[current project status](docs/PROJECT_STATUS.md) there.

Project milestones and acceptance criteria: [`docs/roadmap.md`](docs/roadmap.md).

## Product target

**Produce original SCUMM v6 game data that runs in ScummVM.** The author never
needs to know about compilers or game file formats. Compatibility with an
original DOS SCUMM interpreter is a *separate optional goal*, not an assumption.
AGS is **not** an export target. The first integration candidate is ScummC;
its outputs and game recognition must be tested with unmodified ScummVM before
we can claim a working exporter. See `docs/room-and-export-contract.md`.

## Run tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

The early deterministic core supports Boolean state, atomic actions, reachability,
dead-end detection, typed object/action changes, orphan consolidation with
container dependencies, structured change reports and atomic JSON persistence
with revision checks. It includes a story bible (`story.py`) with
chapters, scenes, characters, items and puzzles, a deterministic story compiler,
typed story changes and a strict JSON protocol for untrusted AI proposals.
The early core predates the [current browser editor](#gradio-studio-erste-lokale-vorschau).
It also generates SCUMM-v6 graphics, room scripts and linked game fixtures.
The linked fixture still uses an external GPL ScummC bootstrap and a temporary
ScummVM game identity, so it is not a standalone release-ready export.
`targets.py` defines the SCUMM v6 target policy and a fail-closed export gate.

## SCUMM toolchain research (historical probes)

These early feasibility probes document their own limits, not the current Studio. For current original games, save/load, connected puzzles and actor scenes, see the chapter links and project status above.

The CLI probe `PYTHONPATH=src python -m adventure_studio.scumm_probe GAME_DIRECTORY`
checks for non-empty matching `.000`/`.001` files and asks unmodified ScummVM
to detect them. This is an **early gate only**, not a playability test.

An experimental GitHub Actions workflow, `Experimental SCUMM v6 compatibility
probe`, builds the upstream ScummC sample on Ubuntu and attempts recognition
using stock ScummVM. It runs on relevant probe changes or manually. A red run
is diagnostic and not a product-release failure. Build success, game detection,
actual launch and save/load are separate acceptance gates.

The workflow tests **three distinct detection cases**: our normally linked
`studio.000/.001` files, the untouched upstream sample, and a separate
`tentacle.000/.001` research fixture created with ScummC's documented
`-key 0x69` compatibility option. The last case deliberately identifies as
Day of the Tentacle: it is useful for isolating detection failures, but is
**not** proof of native recognition, general ScummVM compatibility, or a
shippable game. Detection probes do not hide compiler/linker failures.

The experimental `scumm_launch.py` smoke test starts the isolated `tentacle`
compatibility fixture in an Xvfb display. It waits up to twenty seconds until
the blue initial room is actually rendered, then observes six more seconds
of scripted movement. It uploads start/end
screenshots (`.png`, plus raw `.xwd`), an ImageMagick difference image, a JSON
pixel-change report and console logs as Actions artifacts. The comparison
uses a 5% pixel color tolerance and requires at least 500 changed pixels.
This detects a stationary or entirely unchanged output but does not by itself
prove interactions or save/load. For the fixed 1024x768
test display it additionally samples pixel `(700,280)` in both screenshots:
the scripted two-screen room must visibly transition from blue sky to orange
sky (RGB tolerance 25/channel). That is a reproducible camera-pan signature,
but is not proof of smooth scrolling or arbitrary-room behavior. Those remain
separate integration milestones.

The live gameplay probe clicks the original SCUMM verbs and checks rendered
pixels through the sequence: locked door rejects entry, key pickup moves its
sprite to the inventory, `Use` opens the door, then a separate click enters
the goal room. A further research gate tests return to the first room and
object persistence. This early probe did not verify save/load.

## Story JSON to SCUMM (historical adapter)

The early story adapter represented a story as a versioned, code-free JSON document.
An example is checked into [`examples/mini_story.json`](examples/mini_story.json).
Generate the corresponding project model, SCUMM room sources and pixel assets:

```bash
PYTHONPATH=src python -m adventure_studio.story_document examples/mini_story.json build/story
```

The bounded adapter supports two scenes, up to three required inventory items,
an unlock puzzle and decorations. Unsupported narrative mechanics fail closed.
The GitHub research workflow also compiles this independent story fixture with
ScummC, runs a full single-key puzzle interaction in ScummVM and uploads a
`story-playable-preview` artifact for manual testing. The story-derived
key pickup, door unlock and goal-room transition passed in workflow
[#42021639269](https://github.com/nauen/adventure_studio/actions/runs/42021639269).
That early fixture did not verify multi-item gameplay or save/load.
See [`docs/project-format.md`](docs/project-format.md) for the precise contract.

`scumm_assets.py` now emits an original 640×200 indexed BMP and a SCUMM-v6
`room` source with data-driven object hotspots, LookAt and PickUp handlers.
The experimental workflow attempts to compile the room and link it with the
upstream example's global startup scripts. This is **not yet** a standalone
game whose bootstrap was independently written by Adventure Studio. The
research adapter `scumm_bootstrap.py` retargets the original GPL demo's
bootstrap to our generated room, with exact-match safety checks. This requires
compatible upstream assets and carries the upstream code's license obligations.
The pipeline also replaces the upstream road
demo background with our generated image, rebuilds the *complete upstream demo*
and attempts stock ScummVM detection. That verifies parts of the exporter
chain without misrepresenting upstream game logic as our own. At that stage, linking our own global scripts, actors and interactions was unfinished.

## Boundaries

The AI should eventually propose typed project operations, not executable scripts.
Deterministic validation and state exploration decide whether a proposal may commit.
An incomplete state exploration must fail closed.

Use `adventure_studio.changes.apply_changes` to build a validated candidate
and inspect a complete diff before calling `adventure_studio.storage.save`.
The storage layer uses an atomic file replacement and a SHA-256 revision guard.
Concurrent writers must be serialized by a higher-level repository service;
the guard alone is not a multiprocess lock.

## Story-first workflow (original implementation)

1. Describe the plot using the immutable dataclasses in `story.py`.
2. `validate_story` checks references; `compile_story` translates a restricted
   puzzle vocabulary into generic actions; `verify_story` rejects softlocks.
3. An AI client can submit bounded JSON operations through
   `story_protocol.parse_operations`; no submitted code is evaluated.
4. `story_changes.edit_story` applies all operations on a candidate, validates
   the complete result and returns an explicit before/after report.

The original story compiler supported item pickup, scene-unlock puzzles and a
final puzzle goal. Its early scope excluded dialogue trees, multi-step crafting,
item consumption, positioning and dynamic story generation; this is not the scope of the present Studio.

Dead-end analysis uses reverse reachability from winning states, so loops that
cannot reach a goal are classified as dead ends too. The current model remains
deliberately small: Boolean flags and predefined actions only.
# Gradio Studio (erste lokale Vorschau)

**Direkt im Browser über GitHub Codespaces:**

1. Repository auf GitHub öffnen, `Code` → `Codespaces` →
   `Create codespace on main` auswählen.
2. Beim ersten Start installiert die `.devcontainer/devcontainer.json`
   die optionalen Gradio-Abhängigkeiten. Danach startet das Studio auf
   **Port 7860** automatisch.
3. GitHub öffnet den weitergeleiteten Port im Browser. Falls das nicht
   automatisch passiert: in Codespaces den Reiter **Ports** öffnen und bei
   **Adventure Studio (7860)** auf die Webadresse klicken.

Der weitergeleitete Port bleibt standardmäßig **privat** und erfordert
GitHub-Anmeldung. Bitte den Port nicht öffentlich freigeben, solange das
Studio keine eigene Anmeldung implementiert hat. Codespaces hat ein separates
monatliches Nutzungskontingent; aktiven Codespace bei Nichtgebrauch stoppen.
In neuen Codespaces wird die ScummC-Toolchain beim ersten Einrichten aus
einem **festgelegten Upstream-Commit** kompiliert. Das kann einige Minuten
dauern; danach ist der Compilerpfad bereits im Studio gesetzt. Bei einer
lokalen Installation ohne Codespaces kannst du einen vorhandenen ScummC-Pfad
weiterhin selbst angeben. Für geometrische Laufbox-Bedingungen verwendet
das verwaltete Profil eine gezielte Korrektur des SCUMM-v6-Befehls
`isActorInBox(Figur, Box)`. Wenn du stattdessen einen externen Compiler
auswählst, prüft das Studio diesen Befehl nur bei einem Export, der ihn
wirklich braucht. Der ausgewählte Compiler wird dabei nicht verändert.
Das verwaltete Linux-Profil ist nach Installation von `.[studio]` über
`bash .devcontainer/install-scummc.sh` installierbar; es verwendet einen
separaten Cache-Ordner.

**Aus dem qualifizierten Python-Paket (Ubuntu 24.04 / Python 3.12):** Den
[aktuellen Releasekandidaten](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18446369015) entpacken; der mitgelieferte
Bootstrap erstellt das separat verwaltete Compilerprofil. Bei minimalem
Ubuntu zunächst fehlende Voraussetzungen installieren:

```bash
sudo apt-get update && sudo apt-get install python3.12-venv git
```

Internet und sudo für die Compiler-Abhängigkeiten sind erforderlich.
Zum reinen Spielen der mitgelieferten Spiele wird nur ScummVM benötigt.
Das Wheel lässt sich danach in einer frischen Umgebung installieren und
aus jedem Arbeitsverzeichnis starten. [Vollständiger Startweg](docs/acceptance/CLEAN_WHEEL_START_PLAN.md).

```bash
python -m pip install '/pfad/adventure_studio-0.1.0-py3-none-any.whl[studio]'
ADVENTURE_STUDIO_SCUMMC=/pfad/zu/scummc python -m adventure_studio.studio_gradio
```

[Aktueller Nachweis unter Ubuntu 24.04 mit Python 3.12](docs/acceptance/CLEAN_WHEEL_START_PLAN.md#aktueller-5-setup-abnahmenachweis):
Projekt normal öffnen, am Desktop und Handy identisch exportieren,
Spiel in unverändertem ScummVM starten. Der aktuelle Kandidat ist eine geprüfte Wheel-Distribution, kein
Offlinemedium oder universeller Installer und ersetzt den Codespaces-Weg nicht.

Der erste Editor verwendet dasselbe validierte Storymodell wie der
deterministische SCUMM-Exporter. In einem Python-3.11+-Environment:

```bash
python -m pip install -e '.[studio]'
python -m adventure_studio.studio_gradio
```

Die **Projektübersicht** zeigt die Story als Katalog und Beziehungsgraph:
Kapitel, Szenen, Charaktere, Gegenstände samt Positionen, Rätsel,
Inventarbedingungen und Rezeptkombinationen. Eine Galerie zeigt die
momentan deterministisch erzeugten Raumhintergründe. Nach der Bestätigung
eines Edits wird die gesamte Übersicht aus dem neuen Storymodell
aktualisiert. Das ist eine reine Lesesicht; sie fügt keine zweite Datenhaltung
hinzu. **Historischer Stand der ersten Dialogintegration:** Das Storyformat v4 enthielt Dialogknoten, Antwortverzweigungen
und referenzierte Bilder und Sprachclips. Die Übersicht zeigt diese Daten,
aber die Binärbilder werden noch nicht geladen. Der eigentliche SCUMM-Export
unterstützt **erste lineare Gespräche und experimentelle Antwortauswahl**: Die Figur erscheint
als anklickbarer Platzhalter-Hotspot und über „Talk to“ wird zeilenweise
Text angezeigt (noch als Ego-Text, keine echte NPC-Sprechblase). Bei einer
Auswahl werden bis zu drei Antwortobjekte im Raum ein-/ausgeblendet.
Die tatsächliche ScummVM-Bedienbarkeit dieser neuen Antworten muss noch
im neuen CI-Klicktest nachgewiesen werden. Dieser erzeugt ein
`dialogue-interaction-evidence`-Artefakt mit Vorher-/Nachher-Screenshots,
JSON-Bericht und Log. Ein separater Workflow **SCUMM dialogue gameplay smoke**
führt den gleichen Test unabhängig von der großen Forschungsprobe aus und
liefert `dialogue-game-preview` und `dialogue-evidence`. Verschachtelte Dialoge
und externe Bild-/Sprach-Assets melden eine explizite
Exportwarnung. Alte
Story-Dateien v1/v2/v3 bleiben vollständig lesbar.
Die heutigen Referenzkapitel belegen stattdessen eigene animierte NPCs, direkt
wählbare Dialogantworten, lokale Stimmen und normalen Studio-Export. Im
Reiter **Dialogzeilen** lassen sich Gespräche und Sprechtexte bearbeiten;
die aktuellen Autorenwege und Grenzen stehen im Projektstatus.

Gradio öffnet eine lokale Oberfläche im Browser. Die Offline-Bearbeitung
braucht weiterhin weder ComfyUI noch einen API-Key.
Du kannst eine vorhandene Story-JSON laden, Kapitel und Szenen prüfen,
Szenentitel und -texte bearbeiten, Gegenstände umbenennen, Dekorationen
hinzufügen, Rätseltitel und benötigte Inventargegenstände bearbeiten und
eine Raumvorschau mit Hotspots anzeigen. Du kannst physische Gegenstände
per Klick in die Raumvorschau oder durch X/Y-Eingabe positionieren. Die
Koordinaten werden mit stabilen IDs im **versionierten Story-JSON v3**
gespeichert; vorhandene Storys v1/v2 bleiben kompatibel. Jede Änderung läuft
durch den Story-Solver und den SCUMM-Adapter. Ungültige Änderungen werden
abgewiesen. Erst **Änderung prüfen** zeigt den deterministischen Bericht,
danach übernimmt **Geprüfte Änderung jetzt übernehmen** die geprüfte Version.
Über **Geprüfte Story
exportieren** lädst du die aktuelle JSON-Datei herunter. Änderungen bleiben
bis dahin nur in der laufenden Sitzung und überschreiben keine Projektdateien.

Im Reiter **KI-Story-Regie** lassen sich Änderungswünsche frei formulieren.
Optional kann das Studio daraus über die OpenAI Responses API strukturierte
Story-Operationen erzeugen. Die KI schreibt **keinen** SCUMM-/Python-Code und
verändert die Story nicht direkt: Ein typisierter JSON-Parser, der Story-Solver,
die Konsolidierung und der SCUMM-Adapter prüfen den Vorschlag. Die Vorschau
zeigt alte und neue Werte, einschließlich Startszene und Spielziel eines
zusammenhängenden Entwurfs. Wähle die gewünschten Punkte aus, korrigiere bei
Bedarf einen Feldwert und klicke **Auswahl prüfen**. Erst **Geprüfte Auswahl
übernehmen** ändert das Projekt. Nicht gewählte Punkte bleiben unverändert;
**KI-Entwurf verwerfen** lässt die Story unverändert. Nach einer Änderung am
Projekt oder an der Auswahl ist eine alte Prüfung nicht mehr anwendbar.

KI-Zugriff ist opt-in und kann API-Kosten verursachen. Für diese Funktion:

```bash
python -m pip install -e '.[studio,ai]'
export OPENAI_API_KEY='DEIN_EIGENER_SCHLUESSEL'
python -m adventure_studio.studio_gradio
```

Den Schlüssel als Umgebungsvariable bzw. Secret einrichten, **niemals ins
Repository committen**. Über `ADVENTURE_STUDIO_AI_MODEL` lässt sich das
Modell konfigurieren (Standard `gpt-4.1-mini`). Der Story-Text wird nur bei
Betätigung des KI-Buttons an den Anbieter übertragen; die API-Anfrage setzt
`store=false`. Andere Generatoren können ihre deklarativen JSON-Operationen
über den Importbereich derselben UI zur Prüfung einreichen. Ohne API-Schlüssel
bleiben alle bisherigen lokalen Editierfunktionen nutzbar. Die Anbindung an
ComfyUI bleibt weiterhin ausdrücklich aus.

**Ganze Rolle vertonen:** Im Reiter Native Interaktionsabläufe die Rolle und ein
lokal installiertes Piper-Stimmmodell wählen. Der Editor sammelt die vertonbaren
Gesprächszeilen und authorierten Sprechschritte, lässt die Aussprache korrigieren
und spielt alle vorbereiteten Clips ab. Erst *Geprüfte Stimmen zuordnen* bindet
die Aufnahmen an die Zeilen. Bestehende Stimmen werden standardmäßig nicht
überschrieben. Piper wird nur für die Aufnahme benötigt, nicht zum Spielen oder
Exportieren. Die Texte werden nicht an einen Dienst gesendet.

```bash
python -m pip install -e '.[studio,voice]'
export ADVENTURE_STUDIO_PIPER_MODELS='/pfad/zu/deinen/piper-modellen'
python -m adventure_studio.studio_gradio
```

FFmpeg muss lokal verfügbar sein. Ins Modellverzeichnis gehören die gewählten
Piper-ONNX-Modelle mitsamt ihrer jeweiligen `.onnx.json`-Konfiguration. Lizenz
und Eignung der Stimme für das eigene Spiel prüfen. Es werden keine Modelle
automatisch heruntergeladen.

Unter **Spielbares SCUMM-ZIP erzeugen** kann der Editor außerdem die Story
mit der **in Codespaces automatisch eingerichteten** oder einer lokal
vorhandenen ScummC-Toolchain in ein ZIP exportieren. In Codespaces ist der
Compilerpfad vorbelegt; lokal kannst du das Verzeichnis eingeben. Beim
eigentlichen Export erfolgen **keine** Downloads.
Die Tools und ihr GPL-Beispielprojekt werden in ein temporäres Arbeitsverzeichnis
kopiert, bevor Ressourcen erzeugt werden; die Originalinstallation wird
nicht geändert. Das ZIP enthält `tentacle.000`, `tentacle.001`, `story.json`
und eine Startanleitung. Die verwendete DOTT-Identität ist weiterhin nur
ein Forschungs-Kompatibilitätstrick, keine eigene ScummVM-Spielerkennung.

Noch nicht enthalten: mehrstufiger KI-Chat, Echtzeit-ScummVM-Spielvorschau, frei ziehbare
Objektsprites und automatisches ComfyUI. Frühe reine Story-Vorschauen verwendeten technische Platzhaltergrafiken;
die aktuellen Studio-Projekte speichern auch die tatsächlich importierten und
bearbeiteten Originalgrafiken.

