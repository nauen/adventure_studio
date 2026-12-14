"""Verify text defaults from the real Studio ZIP in unmodified ScummVM."""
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
from adventure_studio.scumm_room_notice import (
    RASTER_TEXT_KIND, RASTER_TEXT_LAYOUT_KIND, ROOM_NOTICE_KIND, SHARED_TEXT_LAYOUT_KIND,
)
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
NOTICE, DEFAULT, OVERRIDE = (168, 22), (168, 52), (168, 94)
ROWS = [
    ("Close", SHARED_TEXT_LAYOUT_KIND, "", NOTICE),
    ("Close", RASTER_TEXT_LAYOUT_KIND, "", DEFAULT),
    ("Close", RASTER_TEXT_KIND, "IIIIIII", None),
    ("LookAt", RASTER_TEXT_KIND, "EXTRA", OVERRIDE),
    ("Pull", RASTER_TEXT_KIND, "BLOCK", None),
    ("Open", ROOM_NOTICE_KIND, "NOTICE", None),
]
LAYOUTS = (RASTER_TEXT_LAYOUT_KIND, SHARED_TEXT_LAYOUT_KIND)
LINKED = ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json")


def hashes(game):
    return {name: sha256((game / name).read_bytes()).hexdigest() for name in LINKED}


def expect_document(raw):
    for verb, kind, message, point in ROWS:
        raw = append_sequence_step(raw, ROOM, PANEL, verb, kind, None, None,
                                   "color:3" if kind in LAYOUTS else "text-default", None,
                                   *(point or (None, None)),
                                   "left" if kind in LAYOUTS else None, subtitle=message)
    return raw


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select
    from gradio_browser_v6_script_cache import choose_action

    source, authored = (output / name for name in ("source.studio.json", "authored.studio.json"))
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, raw = parse_studio_project(source.read_text())
    expected = expect_document(raw)
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True,
                                 executable_path=os.environ.get("TEST_CHROME_PATH"), args=["--no-sandbox"])
        expect.set_options(timeout=65000)
        for width, entry in ((1440, source), (430, authored)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(65000)
            try:
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                if width == 1440:
                    for verb, kind, message, point in ROWS:
                        select(page, "native-action-verb", verb)
                        choose_action(page, kind)
                        if kind in LAYOUTS:
                            expect(page.locator("#native-shared-text-layout-help")).to_be_visible()
                            expect(page.locator("#native-notice-text")).not_to_be_visible()
                            select(page, "native-action-target", "Palettenplatz 3")
                            page.get_by_role("radio", name="Linksbündig", exact=True).check()
                        else:
                            select(page, "native-action-target", "Standard")
                            page.locator("#native-raster-alignment").get_by_role(
                                "radio", name="Standard", exact=True).check()
                            page.locator("#native-notice-text textarea").fill(message)
                        for axis, n in zip(("x", "y"), point or (None, None)):
                            field = page.locator(f"#native-notice-{axis} input")
                            field.fill("" if n is None else str(n))
                            field.press("Tab")
                        page.locator("#native-action-add").click()
                        result = kind.removesuffix(" setzen") if kind in LAYOUTS else message
                        expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(result)))
                    download(page, "studio-project-save", "studio-project-download", authored)
                    actual_story, actual = parse_studio_project(authored.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
                select(page, "native-action-step-pick", "2. Bildtextvorgabe (168, 52): linksbündig")
                expect(page.locator("#native-notice-x input")).to_have_value("168")
                expect(page.locator("#native-notice-y input")).to_have_value("52")
                expect(page.locator("#native-notice-text")).not_to_be_visible()
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failed.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()
    archive = output / "game-430.zip"
    assert (output / "game-1440.zip").read_bytes() == archive.read_bytes()
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {name: sha256(linked.read(name)).hexdigest() for name in LINKED}
    (output / "browser-raster-default.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": files, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "saved_sha256": sha256(authored.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_dialogue_probe import _click as click
    from adventure_studio.scumm_station_probe import PANELS
    from replay_station_cue_capture import VERBS

    boxes = tuple((192 + 2*x-4, 184 + 2*y-4, 192 + 2*x+190, 184 + 2*y+27)
                  for x, y in (NOTICE, DEFAULT, OVERRIDE))

    def screen():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(before, after):
        return [sum(ImageChops.difference(before.crop(box), after.crop(box)).convert("L").histogram()[35:])
                for box in boxes]

    def park_cursor():
        run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    park_cursor()
    time.sleep(.35)
    result = {}
    for verb, expected, label in (("Close", 1, "default"), ("LookAt", 2, "override"),
                                  ("Pull", 1, "default-again"), ("Open", 0, "ordinary-notice")):
        before = screen()
        click(*VERBS[verb])
        time.sleep(.18)
        click(*PANELS["status"][2])
        park_cursor()
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            scene = screen()
            diff = changed(before, scene)
            if diff[expected] >= 70 and all(n < 25 for i, n in enumerate(diff) if i != expected):
                scene.save(output / f"{label}.png")
                result[label] = diff
                break
            time.sleep(.05)
        else:
            before.save(output / f"{label}-before.png")
            scene.save(output / f"{label}-missing.png")
            raise AssertionError(f"{label}: expected pixels in region {expected}, observed {diff}")
    return result


def native(output):
    from adventure_studio.scumm_station_probe import run as station

    archive = output / "game-430.zip"
    meta = json.loads((output / "browser-raster-default.json").read_text())
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256((output / "authored.studio.json").read_bytes()).hexdigest() == meta["saved_sha256"]
    assert (output / "game-1440.zip").read_bytes() == archive.read_bytes()
    game = output / "linked"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in LINKED:
            (game / name).write_bytes(linked.read(name))
    assert hashes(game) == meta["linked_sha256"]
    observed = station(game, output / "render", game / "project.json",
                       service_check_only=True, service_observer=observe)
    assert observed["service_check_passed"]
    ends = station(game, output / "ends", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-raster-default.json").write_text(json.dumps({
        **meta, "observed": observed["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[2])
    output.mkdir(parents=True, exist_ok=True)
    {"browser": browser, "native": native}[sys.argv[1]](output)
