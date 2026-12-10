"""Author, reopen and replay a live playfield cursor in Station 7."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_cursor import CAPTURE_PLAYFIELD_CURSOR, RESTORE_PROJECT_CURSOR
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import DRAW_SCREEN_RECTANGLE_KIND, append_sequence_step, sequence_step_fields
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
RECT = (100, 54, 112, 63)
HOTSPOT = (3, 2)
MARKER, INSET = (240, 175, 95), (225, 80, 180)
LINKED = ("tentacle.000", "tentacle.001", "project.json")
VERBS = {"Open": (230, 534), "Pull": (420, 562), "Close": (232, 565)}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    # Draw two visible colors in a place that remains unchanged without this action.
    for rect, color in ((RECT, 2), ((104, 57, 107, 60), 7)):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", DRAW_SCREEN_RECTANGLE_KIND,
                                   None, None, None, color, *rect[:2], rectangle_corner=rect[2:])
    return story, raw


def verify_fields(raw):
    capture = sequence_step_fields(raw, f"{ROOM}|{PANEL}|Pull", 0)
    assert capture[0] == CAPTURE_PLAYFIELD_CURSOR
    assert (*capture[5:7], *capture[9:11], *capture[11:13], capture[4]) == (*RECT, *HOTSPOT, 255)
    assert sequence_step_fields(raw, f"{ROOM}|{PANEL}|Close", 0)[0] == RESTORE_PROJECT_CURSOR


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    seed, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "cursor.studio.json", "desktop.zip", "adventure.zip")
    )
    story, raw = fixture()
    seed.write_text(canonical_studio_project(story, raw))
    numbers = ("native-action-x", "native-action-y", "native-rectangle-x", "native-rectangle-y",
               "native-cursor-hotspot-x", "native-cursor-hotspot-y", "native-action-amount")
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
                for verb, label in (("Pull", CAPTURE_PLAYFIELD_CURSOR), ("Close", RESTORE_PROJECT_CURSOR)):
                    if width == 1440:
                        select(page, "native-action-verb", verb)
                        kinds = page.locator("#native-action-kind")
                        field = kinds.get_by_role("combobox")
                        field.click()
                        field.fill(label)
                        kinds.get_by_role("option", name=label, exact=True).click()
                        expect(field).to_have_value(label)
                        if verb == "Pull":
                            for elem, value in zip(numbers, (*RECT, *HOTSPOT, 255)):
                                field = page.locator(f"#{elem} input")
                                expect(field).to_be_visible()
                                field.fill(str(value))
                                field.press("Tab")
                        page.locator("#native-action-add").click()
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(label)))
                    if verb == "Pull":
                        for elem, value in zip(numbers, (*RECT, *HOTSPOT, 255)):
                            expect(page.locator(f"#{elem} input")).to_have_value(str(value))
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
    (output / "browser-playfield-cursor.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": digest(mobile), "saved_sha256": digest(saved),
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_station_probe import PANELS
    from replay_station_authored_animation_marker import click

    def frame():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def move(point):
        subprocess.run(["xdotool", "mousemove", *map(str, point)], check=True, timeout=5)
        time.sleep(.17)

    def act(verb):
        click(VERBS[verb])
        click(PANELS["status"][2])
        move((10, 10))

    pointer = (244, 240)
    box = (220, 217, 276, 274)
    move((640, 430))
    before = frame().crop(box)
    move(pointer)
    standard = frame().crop(box)
    assert ImageChops.difference(standard, before).getbbox() is not None, "Default pointer not captured"
    act("Open")
    left, top = 192 + 2 * RECT[0], 184 + 2 * RECT[1]
    w, h = (RECT[2] - RECT[0] + 1) * 2, (RECT[3] - RECT[1] + 1) * 2
    source_box = (left, top, left + w, top + h)
    for _ in range(25):
        painted = frame().crop(source_box)
        colors = painted.getcolors(w * h)
        if all(any(count >= 12 and max(abs(a - b) for a, b in zip(color, target)) <= 5
                   for count, color in colors) for target in (MARKER, INSET)):
            break
        time.sleep(.08)
    else:
        frame().save(output / "marker-missing.png")
        raise AssertionError("The live marker did not change")
    painted.save(output / "source.png")
    act("Pull")
    move(pointer)
    cursor = frame()
    cursor.save(output / "captured-pointer.png")
    left, top = (pointer[0] - 2*HOTSPOT[0], pointer[1] - 2*HOTSPOT[1])
    sampled = cursor.crop((left, top, left + w, top + h))
    assert ImageChops.difference(sampled, painted).getbbox() is None, "Live pixels or hotspot differ"
    act("Close")
    move(pointer)
    restored = frame()
    restored.save(output / "restored-pointer.png")
    assert ImageChops.difference(restored.crop(box), standard).getbbox() is None, "Project pointer did not return"
    return {"copied_exact_live_pixels": True, "exact_hotspot": True, "project_pointer_restored": True}


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-playfield-cursor.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "cursor.studio.json", "desktop.zip"))
    assert digest(archive) == digest(desktop) == meta["archive_sha256"] and digest(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == meta["linked_sha256"]
    proof = play_station(game, output / "cursor-replay", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert proof["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-playfield-cursor.json").write_text(json.dumps({
        **meta, **proof["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
