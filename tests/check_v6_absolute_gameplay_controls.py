"""Prove absolute choices in the normal editor and the exact stock export."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_project import GAMEPLAY_CONTROL_LABELS, GameplayControlStep, parse_document
from adventure_studio.scumm_station_probe import PANELS, _measure, run as play_station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, edit_room_cue_action, save_room_cue,
                                               sequence_scene_input_context, sequence_steps,
                                               set_sequence_scene_input, set_sequence_skippable)
from replay_station_authored_animation_marker import click
from replay_station_v6_scene_input import AREA, COLOR, CURSOR_AREA
from station_live_caption_scenario import PANEL, ROOM, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"
ALARM = "AlarmPanel"
REPLACEMENTS = {
    "Open": ((3, "hard_input_on"),),
    "Pull": ((1, "hard_cursor_off"), (3, "hard_cursor_on")),
    "LookAt": ((1, "hard_input_off"), (3, "hard_input_on")),
}
PALETTE = {key: "#%02x%02x%02x" % COLOR[key] for key in ("ready", "acted", "frozen")}
OPEN, CLOSE, PULL, LOOK = (230, 534), (232, 565), (399, 552), (310, 534)


def source():
    story, raw = seed()
    raw, cue = save_room_cue(raw, ROOM, None, "Normale Eingabe nach Test freigeben", scope="game")
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Warten", amount=5)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spieleingabe freigeben")

    def add(panel, verb, kind, value=None, *, target=None, text=None):
        nonlocal raw
        raw = append_sequence_step(raw, ROOM, panel, verb, kind, None, None, target, value, subtitle=text)

    def signal(panel, verb, color):
        add(panel, verb, "Raumfarbe setzen", 12, text=PALETTE[color])

    signal(PANEL, "Open", "ready")
    add(PANEL, "Open", "Spieleingabe sperren")  # second input owner
    add(PANEL, "Open", "Warten", 3)
    add(PANEL, "Open", "Warten", 1)  # replaced with absolute on in Chrome
    add(PANEL, "Open", "Spieleingabe freigeben")  # cancelled old author owner
    signal(PANEL, "Open", "frozen")
    add(PANEL, "Open", "Warten", 8)
    key = f"{ROOM}|{PANEL}|Open"
    raw = set_sequence_skippable(raw, key, True)
    raw = set_sequence_scene_input(raw, key, True, True, sequence_scene_input_context(raw, key))
    for verb in ("Pull", "LookAt"):
        signal(PANEL, verb, "ready")
        add(PANEL, verb, "Warten", 1)  # absolute off
        add(PANEL, verb, "Warten", 4)
        add(PANEL, verb, "Warten", 1)  # absolute on
    signal(ALARM, "Close", "acted")
    signal(ALARM, "Pull", "ready")
    add(ALARM, "Pull", "Spieleingabe sperren")
    add(ALARM, "Pull", "Hintergrundablauf starten", target=cue)
    return story, raw


def verify_model(raw):
    doc = parse_document(raw)
    for verb, replacements in REPLACEMENTS.items():
        [seq] = [item for item in doc.interaction_sequences
                 if (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, verb)]
        for index, operation in replacements:
            assert seq.steps[index] == GameplayControlStep(operation)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = source()
    input_file, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "hard-controls.studio.json", "desktop.zip", "adventure.zip")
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
                select(page, "native-hotspot", PANEL)
                report = page.locator("#native-action-steps textarea")
                for verb, replacements in REPLACEMENTS.items():
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    prior = sequence_steps(raw, f"{ROOM}|{PANEL}|{verb}")
                    for index, operation in replacements:
                        label = GAMEPLAY_CONTROL_LABELS[operation]
                        if width == 1440:
                            select(page, "native-action-step-pick", f"{index+1}. {prior[index]}")
                            expect(page.locator("#native-action-step-selection textarea")).to_have_value(
                                re.compile(rf"/ Schritt {index+1}$"))
                            action = page.locator("#native-action-kind")
                            field = action.get_by_role("combobox")
                            field.click()
                            field.press("Control+a")
                            field.press_sequentially(label, delay=10)
                            action.get_by_role("option", name=label, exact=True).click()
                            page.locator("#native-action-replace").click()
                        expect(report).to_have_value(re.compile(rf"^{index+1}\. " + re.escape(label), re.M))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    restored_story, restored = parse_studio_project(saved.read_text())
                    assert restored_story == story and parse_document(restored).rooms == parse_document(raw).rooms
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
    (output / "browser-hard-controls.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import ImageChops, ImageGrab
    from subprocess import run

    def frame():
        assert process.poll() is None
        return ImageGrab.grab().convert("RGB")

    def move(point):
        run(["xdotool", "mousemove", *map(str, point)], check=True, timeout=5)

    def act(verb, panel="status"):
        click(verb)
        click(PANELS[panel][2])
        move((10, 10))

    def count(image, kind):
        return _measure(image, AREA, COLOR[kind])[0]

    def wait(kind, label):
        limit = time.monotonic() + 8
        while time.monotonic() < limit:
            image = frame()
            if count(image, kind) >= 100:
                image.save(output / f"{label}.png")
                return time.monotonic()
            time.sleep(.08)
        frame().save(output / f"{label}-failure.png")
        raise AssertionError((kind, label))

    def cursor(label):
        move((240, 240))
        time.sleep(.15)
        near = frame()
        move((688, 228))
        time.sleep(.15)
        far = frame()
        near.save(output / f"{label}-near.png")
        far.save(output / f"{label}-far.png")
        patch = ImageChops.difference(near.crop(CURSOR_AREA), far.crop(CURSOR_AREA))
        return sum(pixel != (0, 0, 0) for pixel in patch.getdata())

    assert cursor("initial") >= 4
    act(OPEN)
    wait("ready", "scene-holds-both")
    assert cursor("scene-pointer-hidden") <= 2
    act(CLOSE, "alarm")
    assert count(frame(), "acted") < 100
    wait("frozen", "only-input-forced-on")
    assert cursor("pointer-still-hidden") <= 2
    act(CLOSE, "alarm")
    wait("acted", "old-holds-invalidated")
    run(["xdotool", "key", "Escape"], check=True, timeout=5)
    time.sleep(.5)
    assert cursor("escape-releases-current-pointer-only") >= 4

    act(PULL, "alarm")
    released_at = wait("ready", "fresh-input-hold")
    act(CLOSE, "alarm")
    assert count(frame(), "acted") < 100
    time.sleep(max(0, released_at + 5.5 - time.monotonic()))
    act(CLOSE, "alarm")
    wait("acted", "fresh-input-hold-balanced")

    act(PULL)
    pointer_at = wait("ready", "absolute-pointer-off")
    assert cursor("absolute-pointer-hidden") <= 2
    act(CLOSE, "alarm")
    wait("acted", "input-unaffected")
    time.sleep(max(0, pointer_at + 4.5 - time.monotonic()))
    assert cursor("absolute-pointer-restored") >= 4

    act(LOOK)
    input_at = wait("ready", "absolute-input-off")
    assert cursor("pointer-unaffected") >= 4
    act(CLOSE, "alarm")
    assert count(frame(), "acted") < 100
    time.sleep(max(0, input_at + 4.5 - time.monotonic()))
    act(CLOSE, "alarm")
    wait("acted", "absolute-input-restored")
    return {"cancelled_old_leases": True, "fresh_hold_balances": True, "channels_independent": True}


def native(output):
    meta = json.loads((output / "browser-hard-controls.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "hard-controls.studio.json", "desktop.zip"))
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"] and archive.read_bytes() == desktop.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "hard-controls", game / "project.json",
                         service_check_only=True, service_observer=observe, engine_debug=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-hard-controls.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
