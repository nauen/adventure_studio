"""Show the current room object's resource image in a normal action slot."""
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

from adventure_studio.scumm_action_room_image import ACTION_ROOM_IMAGE_KIND, RESTORE_ACTION_LABEL_KIND
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, import_object_base_image, save_custom_verb, sequence_step_fields,
)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
OBJECT, OBJECT_LABEL = "ActionGlyph", "Sternzeichen"
SCAN, SCAN_ID = "Scan", "ASCustomVerb0"
INK = (225, 80, 180)
DARK, GREEN = (39, 49, 62), (138, 178, 67)
LINKED = ("tentacle.000", "tentacle.001", "project.json")
ACTIONS = (("Open", ACTION_ROOM_IMAGE_KIND), ("Close", RESTORE_ACTION_LABEL_KIND))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fixture():
    from PIL import Image, ImageDraw

    data = json.loads(EXAMPLE.read_text())
    data["story"]["items"].append({"id": OBJECT, "name": OBJECT_LABEL, "description": "Ein farbiges Zeichen.",
                                   "scene_id": ROOM, "role": "decoration"})
    data["story"]["placements"].append({"item_id": OBJECT, "x": 104, "y": 56})
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(json.dumps(data), Path(work)))
        glyph = Image.new("RGB", (16, 16), INK)
        ImageDraw.Draw(glyph).rectangle((5, 5, 10, 10), fill=(240, 175, 95))
        path = Path(work) / "action-glyph.png"
        glyph.save(path)
        raw = import_object_base_image(raw, ROOM, OBJECT, str(path))
    raw, authored = save_custom_verb(raw, None, SCAN, 124, 180, ord("z"))
    assert authored == SCAN_ID
    for verb, hex_color in ((authored, "#8ab243"), ("Pull", "#27313e")):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen",
                                   None, None, None, 9, subtitle=hex_color)
    return story, raw


def verify_fields(raw):
    for trigger, label in ACTIONS:
        assert sequence_step_fields(raw, f"{ROOM}|{PANEL}|{trigger}", 0)[:4] == (
            label, OBJECT if trigger == "Open" else None, None, "verb:" + SCAN_ID,
        )
    project = parse_document(raw)
    verb, = project.custom_verbs
    assert (verb.id, verb.label, verb.x, verb.y, verb.key) == (SCAN_ID, SCAN, 124, 180, ord("z"))


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    seed, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "action-image.studio.json", "desktop.zip", "adventure.zip")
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
                for verb, label in ACTIONS:
                    if width == 1440:
                        select(page, "native-action-verb", verb)
                        select(page, "native-action-kind", label)
                        select(page, "native-action-target", SCAN)
                        if verb == "Open":
                            select(page, "native-action-actor", f"{OBJECT_LABEL} ({OBJECT})")
                        page.locator("#native-action-add").click()
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(label)))
                    expect(page.locator("#native-action-target [role=combobox]")).to_have_value(SCAN)
                    if verb == "Open":
                        expect(page.locator("#native-action-actor [role=combobox]")).to_have_value(f"{OBJECT_LABEL} ({OBJECT})")
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, native = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(native).rooms == parse_document(raw).rooms
                    verify_fields(native)
                download_game(page, archive)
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
    (output / "browser-room-action-image.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": digest(mobile), "saved_sha256": digest(saved),
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import ImageGrab
    from adventure_studio.scumm_station_probe import PANELS, close_rgb
    from replay_station_authored_animation_marker import click
    from replay_station_cue_capture import VERBS

    button, box, roof = (450, 551), (432, 544, 497, 579), (400, 192)

    def picture():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def park_cursor():
        # For software cursors, leaving the game window can leave the last
        # drawn cursor behind. Park inside the viewport, away from the bar.
        run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def act(verb):
        if verb == "z":
            run(["xdotool", "key", verb], check=True, timeout=5)
        else:
            click(button if verb == SCAN else VERBS[verb])
        click(PANELS["status"][2])
        park_cursor()

    def wait(label, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            image = picture()
            if predicate(image):
                image.save(output / (label + ".png"))
                return image
            time.sleep(.08)
        picture().save(output / (label + "-missing.png"))
        raise AssertionError(f"Native action image did not reach {label}")

    def color(expected):
        return lambda image: close_rgb(image.getpixel(roof), expected, 10)

    def ink(image, expected):
        return sum(count for count, value in image.crop(box).getcolors(3000)
                   if close_rgb(value, expected, 8))

    def label_pixels(image):
        # The toolbar also contains ink from the adjacent button and a
        # transient inventory arrow. Compare the four letters in place.
        crop = image.crop((442, 546, 490, 563))
        pending = {(x, y) for y in range(crop.height) for x in range(crop.width)
                   if close_rgb(crop.getpixel((x, y)), (123, 68, 180), 8)}
        letters = set()
        while pending:
            island = {pending.pop()}
            queue = list(island)
            while queue:
                x, y = queue.pop()
                for neighbor in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                    if neighbor in pending:
                        pending.remove(neighbor)
                        queue.append(neighbor)
                        island.add(neighbor)
            if len(island) > 4:  # no letter is a single 2x2 raster dot
                letters.update(island)
        return letters

    park_cursor()
    time.sleep(.25)
    original = label_pixels(wait("project-label-visible", lambda image: len(label_pixels(image)) >= 190))
    act(SCAN)
    wait("label-click", color(GREEN))
    act("Pull")
    wait("neutral-before-image", color(DARK))
    act("Open")
    wait("room-image-visible", lambda image: ink(image, INK) >= 500)
    act(SCAN)
    wait("image-click", color(GREEN))
    act("Pull")
    wait("neutral-before-image-key", color(DARK))
    act("z")
    wait("image-key", color(GREEN))
    act("Pull")
    wait("neutral-before-label-restore", color(DARK))
    act("Close")
    wait("project-label-restored", lambda image: label_pixels(image) == original)
    act(SCAN)
    wait("restored-label-click", color(GREEN))
    act("Pull")
    wait("neutral-before-restored-key", color(DARK))
    act("z")
    wait("restored-label-key", color(GREEN))
    return {"room_image_visible": True, "image_mouse_and_shortcut": True,
            "project_label_and_position_restored": True, "restored_mouse_and_shortcut": True}


def native(output):
    from adventure_studio.scumm_binary import _descendants, parse_chunks
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-room-action-image.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "action-image.studio.json", "desktop.zip"))
    assert digest(archive) == digest(desktop) == meta["archive_sha256"] and digest(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == meta["linked_sha256"]
    data = bytes(b ^ 0x69 for b in (game / "tentacle.001").read_bytes())
    assert any(chunk.tag == "VERB" and bytes.fromhex("9e 7c") in data[chunk.offset + 8:chunk.end]
               for chunk in _descendants(parse_chunks(data))), "Native setVerbImage not linked"
    proof = play_station(game, output / "action-image", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert proof["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-room-action-image.json").write_text(json.dumps({
        **meta, **proof["service_observation"], "native_verb_image_opcode": "9e7c",
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
