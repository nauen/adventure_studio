"""Sample the live image (not the asset) using the existing Studio value workflow."""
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

from adventure_studio.scumm_playfield_pixel import PLAYFIELD_PIXEL_VALUE
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    DRAW_SCREEN_RECTANGLE_KIND, append_sequence_step, compose_story_project, replace_sequence_step,
)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
VAR, POINT, LABEL_AT = "PixelIndex", (110, 82), (100, 54)
PAINT = (104, 78, 116, 86)
INK = 7
LINKED = ("tentacle.000", "tentacle.001", "project.json")


def project():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    room = next(item for item in parse_document(raw).rooms if item.name == ROOM)
    original = room.pixels[POINT[1] * room.geometry.room_width + POINT[0]]
    assert original != INK
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                               None, None, "var:" + VAR, 0)
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Raummeldung anzeigen",
                               "var:" + VAR, "", None, None, *LABEL_AT, subtitle="Index: ")
    for verb, value in (("LookAt", original), ("Pull", INK)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raummeldung anzeigen",
                                   None, None, None, None, *LABEL_AT, subtitle=f"Index: {value}")
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", DRAW_SCREEN_RECTANGLE_KIND,
                               None, None, None, INK, *PAINT[:2], rectangle_corner=PAINT[2:])
    expected = replace_sequence_step(raw, f"{ROOM}|{PANEL}|Open", 0, PLAYFIELD_PIXEL_VALUE,
                                     None, None, "var:" + VAR, None, *POINT)
    return story, raw, expected, original, room.palette[INK]


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw, expected, original, ink_rgb = project()
    entry, saved = (output / name for name in ("seed.studio.json", "pixel.studio.json"))
    entry.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True,
                                 executable_path=os.environ.get("TEST_CHROME_PATH"),
                                 args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, source, name in ((1440, entry, "desktop.zip"), (430, saved, "adventure.zip")):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                select(page, "native-hotspot", PANEL)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Open [sonst/immer]")
                x, y = (page.locator(f"#native-action-{axis} input") for axis in ("x", "y"))
                if width == 1440:
                    select(page, "native-action-kind", PLAYFIELD_PIXEL_VALUE)
                    select(page, "native-action-target", f"Variable: {VAR}")
                    for field, value in zip((x, y), POINT):
                        field.fill(str(value))
                        field.press("Tab")
                    for field, value in zip((x, y), POINT):
                        expect(field).to_have_value(str(value))
                    page.locator("#native-action-replace").click()
                expect(page.locator("#native-action-steps textarea")).to_have_value(
                    re.compile(r"Bildschirmfarbe bei \(110, 82\) → PixelIndex"))
                expect(page.locator("#native-action-target [role=combobox]")).to_have_value(f"Variable: {VAR}")
                for field, value in zip((x, y), POINT):
                    expect(field).to_have_value(str(value))
                    if width == 430:
                        rect = field.bounding_box()
                        assert rect and 0 <= rect["x"] and rect["x"] + rect["width"] <= 431
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                download_game(page, output / name)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    archive = output / "adventure.zip"
    assert sha(archive) == sha(output / "desktop.zip")
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {path: sha256(linked.read(path)).hexdigest() for path in LINKED}
    (output / "browser-pixel-value.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": files, "archive_sha256": sha(archive), "saved_sha256": sha(saved),
        "point": POINT, "source_background_index": original, "foreground_index": INK, "foreground_rgb": ink_rgb,
    }, indent=2) + "\n")


def observer(output, process, meta):
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_station_probe import PANELS, close_rgb
    from replay_station_authored_animation_marker import click
    from replay_station_cue_capture import VERBS

    notice = (388, 277, 829, 336)  # Keep the painted witness (y >= 340) outside the text comparison.
    x, y = meta["point"]
    location = 192 + 2*x, 184 + 2*y

    def frame():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def act(verb):
        click(VERBS[verb])
        click(PANELS["status"][2])
        run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def await_frame(label, ready):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            image = frame()
            if ready(image):
                return image
            time.sleep(.04)
        frame().save(output / f"{label}-missing.png")
        raise AssertionError(label)

    def message(verb, label):
        before = frame().crop(notice)
        act(verb)

        def changed(image):
            return sum(ImageChops.difference(image.crop(notice), before).convert("L").histogram()[35:])

        shown = await_frame(label, lambda image: changed(image) >= 100).crop(notice)
        shown.save(output / f"{label}.png")
        await_frame(label + "-clear", lambda image: changed(image) < 20)
        return shown

    assert not close_rgb(frame().getpixel(location), meta["foreground_rgb"], 8)
    baseline = message("LookAt", "known-original-index")
    sampled_before = message("Open", "measured-original-index")
    assert ImageChops.difference(sampled_before, baseline).getbbox() is None
    changed = message("Pull", "known-painted-index")
    assert ImageChops.difference(changed, baseline).getbbox() is not None
    act("Close")
    await_frame("foreground-painted", lambda image: close_rgb(
        image.getpixel(location), meta["foreground_rgb"], 8)).save(output / "foreground-painted.png")
    sampled_after = message("Open", "measured-painted-index")
    assert ImageChops.difference(sampled_after, changed).getbbox() is None
    return {"background_index_confirmed": True, "foreground_index_confirmed": True, "same_point": True}


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-pixel-value.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "pixel.studio.json", "desktop.zip"))
    assert sha(archive) == sha(desktop) == meta["archive_sha256"] and sha(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha(game / name) for name in LINKED} == meta["linked_sha256"]
    watched = play_station(game, output / "pixel-value", game / "project.json",
                           service_check_only=True, service_observer=lambda out, proc: observer(out, proc, meta))
    assert watched["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-pixel-value.json").write_text(json.dumps({
        **meta, **watched["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
