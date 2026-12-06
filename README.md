# Adventure Studio

Gestalte klassische Point-and-Click-Adventures im Browser und exportiere
native **SCUMM-v6**-Spieldaten für ScummVM. Zum Bearbeiten, Speichern und
Exportieren musst du weder generierte Dateien nachbearbeiten noch einen
KI-Anbieter einrichten.

**[Studio starten](#studio-im-browser-starten)** ·
**[Mit einem Referenzspiel beginnen](docs/REFERENCE_ADVENTURES.md)** ·
[Nachgewiesener Projektstand](docs/PRODUCT_ACCEPTANCE.md)

## Vom Projekt zum spielbaren Adventure

1. Starte das [Studio im Browser](#studio-im-browser-starten).
2. Nutze **Gemeinsames Studio-Projekt öffnen**, wenn du bereits eine
   Projektdatei hast. Zum Einstieg kannst du unter **Story-JSON öffnen**
   etwa die [Professor-Story](examples/professor_story.json) laden. Die drei
   [Referenzspiele](docs/REFERENCE_ADVENTURES.md) zeigen Rätsel und Laden
   (**Leuchtturm**), alternative Wege (**Professor**) und Timing und
   Inszenierung (**Station 7**).
3. Nutze **Gesamtes Studio-Projekt speichern** zum Weiterbearbeiten. Wähle
   **Spielbares SCUMM-ZIP erzeugen** für den eigentlichen Spiel-Export.
   Das Projekt und das Spiel-ZIP erfüllen verschiedene Zwecke.
4. Entpacke das ZIP und folge der beiliegenden Startanleitung für
   unverändertes ScummVM. Die aktuelle DOTT-Kompatibilitätskennung ist
   noch keine eigene Spielkennung und kein freigegebenes Release.

Die belegten Autorenabläufe und offenen Produktgates stehen in
[PRODUCT_ACCEPTANCE.md](docs/PRODUCT_ACCEPTANCE.md); der
[ScummC-v6-Abgleich](docs/scumm-v6-reference/SCUMMC_ABGLEICH.md)
führt die technischen Nachweise getrennt. Das Zielprofil ist SCUMM v6,
nicht v7 oder AGS. Kompatibilität mit historischen DOS-Interpretern
ist nicht Teil der vorliegenden ScummVM-Nachweise.

---

[Entwicklungs-Roadmap](docs/roadmap.md) ·
[Technischer Dokumentationsindex](docs/scumm-v6-reference/DOCUMENTATION_INDEX.md) ·
[Projektstatus](docs/PROJECT_STATUS.md)

## Run tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

The automated tests cover the validated Story model, the native exporter
and the editing service. Product acceptance additionally verifies the
exact authoring and gameplay flows listed above.

## Historical SCUMM toolchain probes

The isolated probes below describe early toolchain research. They are not
the status of the current regular Studio or its reference-game acceptance.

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
object persistence. This early probe does not test save/load; the later
reference-game checks in [PRODUCT_ACCEPTANCE.md](docs/PRODUCT_ACCEPTANCE.md) do.

## Story JSON to SCUMM

The story can now be represented as a versioned, code-free JSON document.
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
Multi-item gameplay and save/load have not yet been verified in ScummVM.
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
chain without misrepresenting upstream game logic as our own. Linking our own
global scripts, actors and interactions is still unfinished.

## Boundaries

The AI should eventually propose typed project operations, not executable scripts.
Deterministic validation and state exploration decide whether a proposal may commit.
An incomplete state exploration must fail closed.

Use `adventure_studio.changes.apply_changes` to build a validated candidate
and inspect a complete diff before calling `adventure_studio.storage.save`.
The storage layer uses an atomic file replacement and a SHA-256 revision guard.
Concurrent writers must be serialized by a higher-level repository service;
the guard alone is not a multiprocess lock.

## Story-first workflow

1. Describe the plot using the immutable dataclasses in `story.py`.
2. `validate_story` checks references; `compile_story` translates a restricted
   puzzle vocabulary into generic actions; `verify_story` rejects softlocks.
3. An AI client can submit bounded JSON operations through
   `story_protocol.parse_operations`; no submitted code is evaluated.
4. `story_changes.edit_story` applies all operations on a candidate, validates
   the complete result and returns an explicit before/after report.

The Story layer defines the semantic design. Native scenes, dialogue,
inventory and gameplay details are covered by the [capability matrix](docs/SCUMM_V6_CAPABILITIES.md).
The Story solver checks symbolic reachability; it does not replace playing
the exported game in ScummVM.

## Studio im Browser starten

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

Das Studio verwendet dasselbe validierte Storymodell wie der
deterministische SCUMM-Exporter. In einem Python-3.11+-Environment:

```bash
python -m pip install -e '.[studio]'
python -m adventure_studio.studio_gradio
```

Die **Projektübersicht** zeigt Kapitel, Szenen, Figuren, Gegenstände,
Rätsel und Dialoge als Katalog und Beziehungsgraph. Der reguläre
Editor bearbeitet auch Raumgrafiken, Hotspots und Wege, native
Interaktionen, Dialoge sowie Animationen und Ton. Welche Abläufe
nachgewiesen sind, steht in der [Funktionsmatrix](docs/SCUMM_V6_CAPABILITIES.md).
Das gemeinsame Studio-Projekt speichert die Story und die nativen
Einstellungen zusammen. **Geprüfte Story exportieren** lädt dagegen nur
die Story als separate JSON-Datei herunter. Ältere Story-Dateien
v1/v2/v3 bleiben lesbar.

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
die Konsolidierung und der SCUMM-Adapter prüfen den *gesamten* Vorschlag.
Der Änderungsbericht zeigt alle hinzugefügten, entfernten und geänderten
Elemente. Erst die ausdrückliche Bestätigung übernimmt ihn. Gegen einen
inzwischen geänderten Story-Stand lässt sich eine alte Vorschau nicht anwenden.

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

Die aktuelle Vorschau ist keine eingebettete ScummVM-Instanz.
Die vollständige Laufzeitprüfung erfolgt am exportierten Spiel.

