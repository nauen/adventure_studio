"""Normal authoring of an immediate native room-object stamp."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_stamp_room_object import STAMP_ROOM_OBJECT
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, import_object_base_image,
                                               import_object_open_image, sequence_step_fields)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
OBJECT, SAVE_PANEL = "StampPanel", "StampSavePanel"
ORIGINAL, MOVED, SAVE_POS = (104, 56), (176, 56), (208, 56)
SPRITES = {1: (60, 220, 90), 2: (225, 80, 180)}
LINKED = ("tentacle.000", "tentacle.001", "project.json")
ACTIONS = (("Open", 2, MOVED), ("Close", 0, None))
POS_INPUTS = ("native-action-x", "native-action-y")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fixture():
    from PIL import Image

    story_data = json.loads(EXAMPLE.read_text())
    for item, name, position in ((OBJECT, "Probezeichen", ORIGINAL), (SAVE_PANEL, "Pruefpult", SAVE_POS)):
        story_data["story"]["items"].append({"id": item, "name": name, "description": name,
                                              "scene_id": ROOM, "role": "decoration"})
        story_data["story"]["placements"].append({"item_id": item, "x": position[0], "y": position[1]})
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(json.dumps(story_data), Path(work)))
        for item, state, color, importer in (
            (OBJECT, 1, SPRITES[1], import_object_base_image),
            (OBJECT, 2, SPRITES[2], import_object_open_image),
            (SAVE_PANEL, 1, (255, 220, 75), import_object_base_image),
        ):
            path = Path(work) / f"{item}-{state}.png"
            Image.new("RGB", (16, 16), color).save(path)
            raw = importer(raw, ROOM, item, str(path))
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Objektzustand setzen",
                               None, None, OBJECT, 1)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Objektzustand setzen",
                               None, None, SAVE_PANEL, 1)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Raumfarbe setzen",
                               None, None, None, 9, subtitle="#27313e")
    raw = append_sequence_step(raw, ROOM, OBJECT, "Push", "Raumfarbe setzen",
                               None, None, None, 9, subtitle="#30faf0")
    for verb, kind in (("Open", "Zwischenstand sichern"), ("Close", "Zwischenstand laden")):
        raw = append_sequence_step(raw, ROOM, SAVE_PANEL, verb, kind, None, None, None, 7)
    return story, raw


def verify_fields(raw):
    for trigger, state, position in ACTIONS:
        fields = sequence_step_fields(raw, f"{ROOM}|{PANEL}|{trigger}", 0)
        assert fields[:7] == (STAMP_ROOM_OBJECT, None, None, OBJECT, state,
                              *(position if position is not None else (None, None)))


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    seed, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "stamp.studio.json", "desktop.zip", "adventure.zip")
    )
    story, raw = fixture()
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True,
                                 executable_path=os.environ.get("TEST_CHROME_PATH"), args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, seed, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                for verb, state, position in ACTIONS:
                    number = page.locator("#native-action-amount input")
                    coords = tuple(page.locator(f"#{elem} input") for elem in POS_INPUTS)
                    if width == 1440:
                        select(page, "native-action-verb", verb)
                        select(page, "native-action-kind", STAMP_ROOM_OBJECT)
                        select(page, "native-action-target", f"Probezeichen ({OBJECT})")
                        number.fill(str(state))
                        number.press("Tab")
                        for widget, value in zip(coords, position if position is not None else ("", "")):
                            widget.fill(str(value))
                            widget.press("Tab")
                        page.locator("#native-action-add").click()
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(STAMP_ROOM_OBJECT)))
                    expect(page.locator("#native-action-target [role=combobox]")).to_have_value(f"Probezeichen ({OBJECT})")
                    expect(number).to_have_value(str(state))
                    for widget, value in zip(coords, position if position is not None else ("", "")):
                        expect(widget).to_have_value(str(value))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, native = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(native).rooms == parse_document(raw).rooms
                    verify_fields(native)
                download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()
    assert digest(desktop) == digest(mobile)
    with ZipFile(mobile) as game:
        verify_fields(game.read("project.json").decode())
        hashes = {name: sha256(game.read(name)).hexdigest() for name in LINKED}
    (output / "browser-room-stamp.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": digest(mobile), "saved_sha256": digest(saved),
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import ImageGrab
    from adventure_studio.scumm_station_probe import PANELS, close_rgb
    from replay_station_authored_animation_marker import click

    buttons = {"Open": (230, 534), "Close": (232, 565), "Pull": (420, 562),
               "Push": (410, 534), "LookAt": (337, 534)}
    roof, dark, cyan = (400, 192), (39, 49, 62), (48, 250, 240)

    def xy(position):
        return 192 + 2*(position[0]+8), 184 + 2*(position[1]+8)

    def picture():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def act(verb, center=None):
        click(buttons[verb])
        click(PANELS["status"][2] if center is None else center)
        run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def wait(label, predicate):
        end = time.monotonic() + 8
        while time.monotonic() < end:
            image = picture()
            if predicate(image):
                image.save(output / (label + ".png"))
                return
            time.sleep(.08)
        picture().save(output / (label + "-missing.png"))
        raise AssertionError(f"Native room stamp did not reach {label}")

    def color(image, point, expected):
        return close_rgb(image.getpixel(point), expected, 10)

    act("LookAt")
    wait("original-image", lambda image: color(image, xy(ORIGINAL), SPRITES[1]))
    act("Open")
    wait("second-image-at-new-position", lambda image:
         color(image, xy(MOVED), SPRITES[2]) and not color(image, xy(ORIGINAL), SPRITES[1]))
    act("Push", xy(ORIGINAL))
    time.sleep(.8)
    assert color(picture(), roof, dark), "Old click target still acts"
    act("Push", xy(MOVED))
    wait("new-click-target", lambda image: color(image, roof, cyan))
    act("Pull")
    wait("before-save", lambda image: color(image, roof, dark))
    act("Open", xy(SAVE_POS))
    end = time.monotonic() + 8
    while time.monotonic() < end and not list(output.glob("station-saves-*/tentacle.c07")):
        time.sleep(.1)
    assert list(output.glob("station-saves-*/tentacle.c07")), "Authored native save did not appear"
    act("Close")
    wait("default-image-without-moving", lambda image: color(image, xy(MOVED), SPRITES[1]))
    act("Close", xy(SAVE_POS))
    wait("loaded-position-and-state", lambda image:
         color(image, xy(MOVED), SPRITES[2]) and not color(image, xy(ORIGINAL), SPRITES[1]))
    act("Push", xy(MOVED))
    wait("loaded-click-target", lambda image: color(image, roof, cyan))
    return {"moved_and_drawn_in_second_state": True, "old_click_target_removed": True,
            "default_state_at_existing_position": True, "saved_and_loaded_picture_and_target": True}


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-room-stamp.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "stamp.studio.json", "desktop.zip"))
    assert digest(archive) == digest(desktop) == meta["archive_sha256"] and digest(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == meta["linked_sha256"]
    proof = play_station(game, output / "room-stamp", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert proof["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-room-stamp.json").write_text(json.dumps({
        **meta, **proof["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
