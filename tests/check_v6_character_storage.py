"""Author ordinary list/grid storage and prove the exact ZIP in stock ScummVM."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, save_state_grid, save_state_list,
                                               set_sequence_condition)
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS
from station_live_caption_scenario import PANEL, ROOM, seed
from test_native_scripted_checkpoint import LOAD, SAVE

LIST, GRID = "Signalcode", "Archivbrett"
BYTE_MODE = "Zeichencodes (0–255)"
LINKED = "project.json", "tentacle.000", "tentacle.001"
INITIAL = "SCUMM_CHARACTER_STORAGE_INITIAL"
CHANGED = "SCUMM_CHARACTER_STORAGE_CHANGED"


def source():
    story, raw = seed()
    raw, list_id = save_state_list(raw, None, LIST, [65, 255, 0, 67])
    raw, grid_id = save_state_grid(raw, None, GRID, [[0, 0, 88], [89, 0, 90]])
    entry = f"var:cell:{list_id}:2"
    cell = f"var:grid:{grid_id}:2:1"

    for target, value in ((entry, 308), (cell, 337)):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                                   None, None, target, value)
    for verb, label, expected in (("LookAt", INITIAL, (255, 89)), ("Close", CHANGED, (52, 81))):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, DEBUG_CHECKPOINT_KIND,
                                   None, None, None, None, subtitle=label)
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|{verb}", entry, expected[0],
                                     second_target=cell, second_value=expected[1])
    for verb, action in (("Open", SAVE), ("Close", LOAD)):
        raw = append_sequence_step(raw, ROOM, "AlarmPanel", verb, action, None, None, None, 19)
    return story, raw


def verify_model(raw):
    doc = parse_document(raw)
    [items] = [item for item in doc.state_lists if item.label == LIST]
    [table] = [item for item in doc.state_grids if item.label == GRID]
    assert items.byte_storage is table.byte_storage is True
    assert items.values == (65, 255, 0, 67)
    assert table.values == ((0, 0, 88), (89, 0, 90))


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = source()
    input_file, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "codes.studio.json", "desktop.zip", "adventure.zip")
    )
    input_file.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, input_file, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                for shape, label, result in (("list", LIST, "Werteliste"), ("grid", GRID, "Wertetabelle")):
                    select(page, f"state-{shape}-select", label)
                    expect(page.locator(f"#state-{shape}-name input, #state-{shape}-name textarea")).to_have_value(label)
                    control = page.locator(f"#state-{shape}-storage").get_by_role("radio", name=BYTE_MODE)
                    if width == 1440:
                        expect(control).not_to_be_checked()
                        control.check()
                        page.locator(f"#state-{shape}-save").click()
                        expect(page.locator(f"#state-{shape}-report textarea")).to_have_value(f"{result} gespeichert.")
                    expect(control).to_be_checked()
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    restored_story, restored = parse_studio_project(saved.read_text())
                    assert restored_story == story
                    assert parse_document(raw).interaction_sequences == parse_document(restored).interaction_sequences
                    verify_model(restored)
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        verify_model(bundle.read("project.json").decode())
        hashes = {path: sha256(bundle.read(path)).hexdigest() for path in LINKED}
    (output / "browser-character-storage.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def observe(output, process):
    log = output / "scummvm.log"
    savepath = Path(next(arg.split("=", 1)[1] for arg in process.args if arg.startswith("--savepath=")))
    slot = savepath / "tentacle.c19"

    def act(verb, panel="status"):
        click(VERBS[verb])
        click(PANELS[panel][2])

    def markers():
        return re.findall(r"DEBUG: (SCUMM_CHARACTER_STORAGE_(?:INITIAL|CHANGED))", log.read_text(errors="replace"))

    def wait(predicate):
        limit = time.monotonic() + 10
        while process.poll() is None and time.monotonic() < limit:
            if predicate():
                return
            time.sleep(.10)
        raise AssertionError((markers(), slot.is_file(), log.read_text(errors="replace")[-1400:]))

    act("LookAt")
    wait(lambda: markers() == [INITIAL])
    act("Open", "alarm")
    wait(slot.is_file)
    saved = sha256(slot.read_bytes()).hexdigest()
    act("Open")
    time.sleep(.5)
    act("Close")
    wait(lambda: markers() == [INITIAL, CHANGED])
    act("Close", "alarm")
    time.sleep(2)
    act("LookAt")
    wait(lambda: markers() == [INITIAL, CHANGED, INITIAL])
    assert sha256(slot.read_bytes()).hexdigest() == saved
    return {"guard_markers": markers(), "checkpoint_sha256": saved,
            "list_255_to_52_and_grid_89_to_81_then_both_restored": True}


def native(output):
    meta = json.loads((output / "browser-character-storage.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "codes.studio.json", "desktop.zip"))
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert archive.read_bytes() == desktop.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "native-codes", game / "project.json",
                         service_check_only=True, service_observer=observe, engine_debug=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-character-storage.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "reference_checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
