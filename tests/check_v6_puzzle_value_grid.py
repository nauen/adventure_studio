"""One real rectangular puzzle table, authored in Studio and played in ScummVM."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from examples.build_professor import EXAMPLE, author_project

LABEL = "Archivtafel"
HINT = "ARCHIVTAFEL OFFEN"
WORD_VALUE = 513
CHOICES = {p: f"Wertetabelle: {LABEL} · Zeile {p[0]}, Spalte {p[1]}" for p in ((1, 3), (2, 1))}
HASH_FILES = ("project.json", "tentacle.000", "tentacle.001")


def proof_fields(native):
    doc = parse_document(native)
    grid, = doc.state_grids
    assert (grid.label, grid.values) == (LABEL, ((0, 0, 0), (0, 0, 0)))
    write, = (seq for seq in doc.interaction_sequences if (seq.room, seq.hotspot_id, seq.verb) == ("Office", "Photo", "Pull"))
    hint, = (seq for seq in doc.interaction_sequences if (seq.room, seq.hotspot_id, seq.verb) == ("Office", "Photo", "LookAt"))
    first, other = (f"grid:{grid.id}:{r}:{c}" for r, c in ((1, 3), (2, 1)))
    assert (write.steps[0].name, write.steps[0].value) == (first, WORD_VALUE)
    assert (hint.condition_variable, hint.condition_state) == (first, WORD_VALUE)
    assert (hint.condition_second_target, hint.condition_second_value) == ("var:" + other, 0)
    assert hint.steps[0].text == HINT


def browser(output, *, only_mobile=False):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download

    output.mkdir(parents=True, exist_ok=True)
    source, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "professor-grid.studio.json", "desktop.zip", "adventure.zip")
    )
    if only_mobile:
        # Resume from the pinned save and desktop archive after a browser-test-only change.
        story, stored = parse_studio_project(saved.read_text())
        proof_fields(stored)
    else:
        with TemporaryDirectory() as work:
            initial_story, initial_native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        # Connect an existing visible answer to the new table in the normal condition editor.
        initial_native = append_sequence_step(initial_native, "Office", "Photo", "LookAt",
                                             "Raummeldung anzeigen", None, None, None, None,
                                             120, 54, subtitle=HINT)
        source.write_text(canonical_studio_project(initial_story, initial_native), encoding="utf-8")

    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        cases = ((430, saved, mobile),) if only_mobile else ((1440, source, desktop), (430, saved, mobile))
        for width, entry, archive in cases:
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def control(id):
                return page.locator(f"#{id} input, #{id} textarea").first

            def field(id, value):
                box = control(id)
                expect(box).to_be_visible()
                box.fill(value)
                box.press("Tab")
                expect(box).to_have_value(value)

            def button(id):
                page.locator(f"#{id}").click(no_wait_after=True)

            def select(page, id, label):
                widget = page.locator(f"#{id}")
                field = widget.get_by_role("combobox")
                expect(field).to_be_visible()
                if field.input_value() == label:
                    return
                field.click(no_wait_after=True)
                option = widget.get_by_role("option", name=label, exact=True)
                if not option.count():
                    # Menus with many action types render a window of rows.
                    # Type the ordinary search rather than expect every row.
                    field.fill(label)
                option.click(no_wait_after=True)
                expect(field).to_have_value(label)

            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(entry))
                expect(control("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
                caption = "Native Interaktionsabläufe"
                tab = page.get_by_role("tab", name=caption, exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name=caption, exact=True).click()
                else:
                    tab.click()
                expect(tab).to_have_attribute("aria-selected", "true")
                expect(control("native-project-report")).to_have_value(
                    re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
                select(page, "native-room", "Office")
                select(page, "native-hotspot", "Photo")
                grid = page.locator("#state-grid-values")

                if width == 1440:
                    field("state-grid-name", LABEL)
                    button("state-grid-add-row")
                    expect(grid.get_by_test_id("cell-1-0")).to_be_visible()
                    for column in (1, 2):
                        button("state-grid-add-column")
                        expect(grid.get_by_test_id(f"cell-1-{column}")).to_be_visible()
                    button("state-grid-save")
                    expect(control("state-grid-report")).to_have_value("Wertetabelle gespeichert.")
                    select(page, "native-action-verb", "Pull")
                    select(page, "native-action-kind", "Spielvariable setzen")
                    select(page, "native-action-target", CHOICES[1, 3])
                    field("native-action-amount", str(WORD_VALUE))
                    button("native-action-add")
                    expect(control("native-action-steps")).to_have_value(re.compile(LABEL + f" · Zeile 1, Spalte 3 = {WORD_VALUE}"))
                    select(page, "native-condition-sequence", "Office / Photo / LookAt [sonst/immer]")
                    expect(control("native-action-steps")).to_have_value(re.compile(HINT))
                    expect(control("native-condition-selection")).to_have_value("Office / Photo / LookAt")
                    select(page, "native-condition-object", CHOICES[1, 3])
                    field("native-condition-state", str(WORD_VALUE))
                    select(page, "native-second-target", CHOICES[2, 1])
                    field("native-second-value", "0")
                    button("native-condition-save")
                    expect(control("native-condition-sequence")).to_have_value(re.compile("Zeile 2, Spalte 1 == 0"))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    story, stored = parse_studio_project(saved.read_text())
                    assert story == initial_story
                    base, edited = map(parse_document, (initial_native, stored))
                    is_hint = lambda item: (item.room, item.hotspot_id, item.verb) == ("Office", "Photo", "LookAt")
                    original_hint, = (item for item in base.interaction_sequences if is_hint(item))
                    changed_hint, = (item for item in edited.interaction_sequences if is_hint(item))
                    assert changed_hint.steps == original_hint.steps
                    assert all(item in edited.interaction_sequences for item in base.interaction_sequences if not is_hint(item))
                    assert edited == replace(base, state_grids=edited.state_grids, interaction_sequences=edited.interaction_sequences)
                    proof_fields(stored)
                else:
                    select(page, "state-grid-select", LABEL)
                    expect(grid.get_by_test_id("cell-1-2")).to_be_visible()
                    sequence = page.locator("#native-condition-sequence").get_by_role("combobox")
                    sequence.click()
                    choice = page.locator("#native-condition-sequence").get_by_role("option").filter(has_text="Photo / LookAt")
                    expect(choice).to_have_count(1)
                    choice.click()
                    expect(control("native-condition-object")).to_have_value(CHOICES[1, 3])
                    expect(control("native-second-target")).to_have_value(CHOICES[2, 1])
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as linked:
        native = linked.read("project.json").decode()
        proof_fields(native)
        assert parse_document(native) == parse_document(compose_story_project(story, stored))
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in HASH_FILES}
    (output / "browser-puzzle-grid.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def native(output):
    from adventure_studio.scumm_binary import _descendants, parse_chunks
    from adventure_studio.scumm_dialogue_probe import run as play_professor
    from replay_professor_state_lists import observe_list

    meta = json.loads((output / "browser-puzzle-grid.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "professor-grid.studio.json", "desktop.zip"))
    assert meta["passed"] and sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"] and desktop.read_bytes() == archive.read_bytes()
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in HASH_FILES} == meta["linked_sha256"]
        for name in (*HASH_FILES, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    boot = bytes(value ^ 0x69 for value in (game / "tentacle.001").read_bytes())
    # Push max-row 1 and max-column 2, then the native dimInt2 opcode.
    dims = bytes.fromhex("00 01 00 02 c0 c7")
    assert any(chunk.tag == "SCRP" and dims in boot[chunk.offset+8:chunk.end]
               for chunk in _descendants(parse_chunks(boot))), "Native rectangular allocation not linked"
    values = observe_list(game, output / "grid-save")
    endings = play_professor(game, output / "both-endings", professor=True,
                             bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    assert endings["passed"] and endings["uninterrupted_ending_exit_code"] == endings["loaded_ending_exit_code"] == 0
    (output / "native-puzzle-grid.json").write_text(json.dumps({
        **meta, **values, "both_endings_passed": True, "native_dim_int_2": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "mobile": lambda output: browser(output, only_mobile=True),
     "native": native}[sys.argv[1]](Path(sys.argv[2]))
