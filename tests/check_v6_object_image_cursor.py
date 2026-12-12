"""An unpainted room asset becomes the cursor in the actual Station 7 export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_cursor import OBJECT_IMAGE_CURSOR, RESTORE_PROJECT_CURSOR, ObjectImageCursorStep
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
OBJECT, LABEL = "Control::Tool", "Werkzeug (Control)"
HOTSPOT, TRANSPARENT = (3, 5), 2
STARTED = "AS_OBJECT_CURSOR_STARTED"


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_raw_pcm_sound import open_project
    from gradio_browser_v6_costume_preload import download, select
    from gradio_browser_v6_script_cache import choose_action

    output.mkdir(parents=True, exist_ok=True)
    seed, save = (output / name for name in ("source.studio.json", "saved.studio.json"))
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle=STARTED)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Warten", None, None, None, 4)
    raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Pull", True)
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True,
                                 executable_path=os.environ.get("TEST_CHROME_PATH"), args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, seed), (430, save)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, mobile=width == 430)
                steps = page.locator("#native-action-steps textarea")
                target = page.locator("#native-action-target").get_by_role("combobox")
                numbers = [page.locator(f"#{elem} input")
                           for elem in ("native-action-x", "native-action-y", "native-action-amount")]
                if width == 1440:
                    select(page, "native-room", ROOM)
                    select(page, "native-hotspot", PANEL)
                    select(page, "native-action-verb", "Pull")
                    choose_action(page, OBJECT_IMAGE_CURSOR)
                    select(page, "native-action-target", LABEL)
                    for field, value in zip(numbers, (*HOTSPOT, TRANSPARENT)):
                        expect(field).to_be_visible()
                        field.fill(str(value))
                        field.press("Tab")
                    page.locator("#native-action-add").click()
                    expect(steps).to_have_value(re.compile("Mauszeiger: Control::Tool"))
                    select(page, "native-action-verb", "Close")
                    choose_action(page, RESTORE_PROJECT_CURSOR)
                    page.locator("#native-action-add").click()
                    expect(steps).to_have_value(re.compile(RESTORE_PROJECT_CURSOR))
                    download(page, "studio-project-save", "studio-project-download", save)
                else:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Pull [sonst/immer]")
                    expect(steps).to_have_value(re.compile("Mauszeiger: Control::Tool"))
                    selector = page.locator("#native-action-step-pick")
                    selector.get_by_role("combobox").click()
                    selector.get_by_role("option", name=re.compile("Mauszeiger: Control::Tool")).click()
                    expect(target).to_have_value(LABEL)
                    for field, value in zip(numbers, (*HOTSPOT, TRANSPARENT)):
                        expect(field).to_have_value(str(value))
                    target.scroll_into_view_if_needed()
                    box = target.bounding_box()
                    assert box and 0 <= box["x"] < box["x"] + box["width"] <= 431
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()
    saved_story, encoded = parse_studio_project(save.read_text())
    assert saved_story == story
    doc = parse_document(encoded)
    assert doc.rooms == parse_document(raw).rooms
    [pull] = [item for item in doc.interaction_sequences if
              (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, "Pull")]
    assert pull.skippable and pull.steps[-1] == ObjectImageCursorStep(OBJECT, *HOTSPOT, TRANSPARENT)


def observe(output, process):
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_dialogue_probe import _click, _run
    from adventure_studio.scumm_station_probe import PANELS, ROOM_COLORS, close_rgb
    from replay_station_cue_capture import VERBS

    log = output / "scummvm.log"
    color = (255, 220, 75)
    pointer = (244, 240)
    left, top = pointer[0] - 2*HOTSPOT[0], pointer[1] - 2*HOTSPOT[1]
    box = (left-4, top-4, left+36, top+36)
    center = (6, 6, 34, 34)

    def capture():
        assert process.poll() is None
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        assert close_rgb(image.getpixel((208, 224)), ROOM_COLORS["service"], 8)
        return image

    def move(pos):
        _run(["xdotool", "mousemove", *map(str, pos)])
        time.sleep(.17)

    def press(verb):
        _click(*VERBS[verb])
        time.sleep(.15)
        _click(*PANELS["status"][2])

    def until(check, label):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            image = capture()
            if check(image):
                image.save(output / f"{label}.png")
                return image
            time.sleep(.09)
        image.save(output / f"{label}-missing.png")
        raise AssertionError(f"Native pointer not observed: {label}")

    def border(image):
        return sum(n for n, rgb in image.crop(box).getcolors(1601) if close_rgb(rgb, color, 8))

    move((640, 430))
    background = capture().crop(box)
    assert sum(n for n, rgb in background.getcolors(1601) if close_rgb(rgb, color, 8)) == 0
    move(pointer)
    standard = capture().crop(box)
    assert ImageChops.difference(standard, background).getbbox() is not None
    results = {}
    for expected, skip in ((1, False), (2, True)):
        prefix = "escape" if skip else "normal"
        press("Pull")
        until(lambda f: log.read_text(errors="replace").count("DEBUG: "+STARTED) == expected, prefix+"-wait")
        if skip:
            _run(["xdotool", "key", "Escape"])
        move(pointer)
        current = until(lambda f: border(f) >= 235, prefix+"-asset-pointer").crop(box)
        # Precisely a 32x32 painted 2x border at the authored offset, with
        # its 28x28 transparent interior leaving the original screen alone.
        assert ImageChops.difference(current.crop(center), background.crop(center)).getbbox() is None
        for y in range(current.height):
            for x in range(current.width):
                on_edge = 4 <= x < 36 and 4 <= y < 36 and not (6 <= x < 34 and 6 <= y < 34)
                assert close_rgb(current.getpixel((x, y)), color, 8) == on_edge, (prefix, x, y)
        results[prefix] = {"border_pixels": 240, "hotspot": HOTSPOT, "transparent_center": True}
        press("Close")
        move(pointer)
        until(lambda f: ImageChops.difference(f.crop(box), standard).getbbox() is None, prefix+"-restored")
    return results


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station
    from check_v6_named_native_inspection import extract

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "game")
    witness = play_station(game, output / "cursor", game / "project.json", service_check_only=True,
                           service_observer=observe, engine_debug=True)
    assert witness["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-object-image-cursor.json").write_text(json.dumps({
        **witness["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.*")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
