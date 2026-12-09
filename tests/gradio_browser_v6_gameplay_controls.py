"""Author persistent input and pointer controls through the regular Station editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, GameplayControlStep, RoomCueStep, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, edit_room_cue_action, save_room_cue,
    sequence_scene_input_context, set_sequence_scene_input,
)
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project, select
from gradio_browser_v6_scene_input import ACTED, FROZEN, PANEL, READY, ROOM
from gradio_browser_v6_script_cache import choose_action
from replay_station_v6_costume_preload import LINKED

INPUT, POINTER = "Eingabe wieder freigeben", "Mauszeiger wieder zeigen"
RELEASE_DELAY = 6
POINTER_PANEL = "AlarmPanel"


def alarm_sequences(raw):
    return tuple(seq for seq in parse_document(raw).interaction_sequences
                 if seq.room == ROOM and seq.hotspot_id in (PANEL, POINTER_PANEL) and seq.verb == "Push")


def seed_project():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    baseline = alarm_sequences(raw)
    ids = {}
    for title in (INPUT, POINTER):
        raw, idx = save_room_cue(raw, ROOM, None, title, scope="game")
        ids[title] = idx
        raw = edit_room_cue_action(raw, ROOM, idx, "steps", "append", kind="Warten", amount=RELEASE_DELAY)
    # Push at either panel belongs to the reference alarm/acknowledgement path.
    # Witness markers must not recolor the foreground during that regression.
    for panel, verb, color in ((PANEL, "Pull", FROZEN), (POINTER_PANEL, "Pull", READY),
                               (PANEL, "Close", ACTED), (PANEL, "Open", READY)):
        raw = append_sequence_step(raw, ROOM, panel, verb, "Raumfarbe setzen", None, None, None, 12, subtitle=color)
    for kind, target, time in (("Spieleingabe sperren", None, None), (ROOM_CUE_START, ids[INPUT], None),
                               ("Warten", None, 10)):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", kind, None, None, target, time)
    key = f"{ROOM}|{PANEL}|Open"
    raw = set_sequence_scene_input(raw, key, True, False, sequence_scene_input_context(raw, key))
    assert alarm_sequences(raw) == baseline
    return story, raw, ids, baseline


def verify(raw, ids, baseline):
    doc = parse_document(raw)
    cues = {cue.label: cue for cue in doc.room_cues}
    assert cues[INPUT].steps == (DelayStep(RELEASE_DELAY), GameplayControlStep("input_on"))
    assert cues[POINTER].steps == (DelayStep(RELEASE_DELAY), GameplayControlStep("cursor_on"))
    actions = {(seq.hotspot_id, seq.verb): seq for seq in doc.interaction_sequences if seq.room == ROOM}
    assert alarm_sequences(raw) == baseline, "Both reference alarm actions must remain unchanged"
    assert actions[PANEL, "Pull"].steps[1:] == (
        GameplayControlStep("input_off"), GameplayControlStep("input_off"), RoomCueStep(ids[INPUT], "start"))
    assert actions[POINTER_PANEL, "Pull"].steps[1:] == (GameplayControlStep("cursor_off"), RoomCueStep(ids[POINTER], "start"))
    assert actions[PANEL, "Open"].block_input and actions[PANEL, "Open"].steps[-1] == DelayStep(10)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, archive = (output / name for name in ("seed.studio.json", "controls.studio.json", "adventure.zip"))
    story, original, ids, baseline = seed_project()
    seed.write_text(canonical_studio_project(story, original))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, seed), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, path, width == 430)
                select(page, "native-hotspot", PANEL)
                for title, action in ((INPUT, "Spieleingabe freigeben"), (POINTER, "Mauszeiger einblenden")):
                    select(page, "room-cue-select", title)
                    if width == 1440:
                        select(page, "room-cue-action", action)
                        expect(page.locator("#room-cue-value")).to_be_hidden()
                        page.locator("#room-cue-add").click()
                        expect(page.locator("#room-cue-status textarea, #room-cue-status input").first).to_have_value(
                            "Aktionen gespeichert: 2 Schritte.")
                    choices = page.locator("#room-cue-step")
                    choices.get_by_role("combobox").click()
                    expect(choices.get_by_role("option", name="2. " + action, exact=True)).to_be_visible()
                    choices.get_by_role("combobox").press("Escape")

                listing = page.locator("#native-action-steps textarea")
                for panel, title, operations in ((PANEL, INPUT, ["Spieleingabe sperren"] * 2),
                                                 (POINTER_PANEL, POINTER, ["Mauszeiger ausblenden"])):
                    select(page, "native-hotspot", panel)
                    pick = f"{ROOM} / {panel} / Pull"
                    select(page, "native-condition-sequence", f"{pick} [sonst/immer]")
                    expect(page.locator("#native-condition-selection input, #native-condition-selection textarea")
                           ).to_have_value(pick)
                    if width == 1440:
                        for index, name in enumerate((*operations, ROOM_CUE_START), 2):
                            choose_action(page, name)
                            if name == ROOM_CUE_START:
                                page.locator("#native-action-cue").get_by_role(
                                    "radio", name=title + " (spielweit)", exact=True).check()
                            else:
                                expect(page.locator("#native-action-amount")).to_be_hidden()
                            page.locator("#native-action-add-selected").click()
                            expect(listing).to_have_value(re.compile(rf"^{index}\. {re.escape(name)}", re.M))
                    expect(listing).to_have_value(re.compile(re.escape(f"{ROOM_CUE_START}: {title}")))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    recovered_story, native = parse_studio_project(saved.read_text())
                    assert recovered_story == story and parse_document(native).rooms == parse_document(original).rooms
                    verify(native, ids, baseline)
                export = output / "desktop.zip" if width == 1440 else archive
                download(page, "native-game-export-button", "native-game-export-file", export)
            except Exception:
                page.screenshot(path=str(output / f"controls-chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    assert (output / "desktop.zip").read_bytes() == archive.read_bytes()
    with ZipFile(archive) as linked:
        verify(linked.read("project.json").decode(), ids, baseline)
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in LINKED}
    (output / "browser-controls-report.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
