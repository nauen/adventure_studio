"""Normal Studio text action formatting, played using the exact saved browser export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as station
from adventure_studio.scumm_verb_presentation import VERB_PRESENTATION_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import save_custom_verb, sequence_step_fields
from check_v6_live_action_bar import CHECK, CYAN, DARK, GREEN, PANEL, ROOM, SCAN_ID, download_game, fixture
from replay_station_cue_capture import VERBS

LONG, SHORT, COLOR = "Scannen jetzt alles", "Scan", 14
PLAN = (("Close", SHORT, None), ("LookAt", LONG, None), ("Open", SHORT, COLOR))
TAIL, NEIGHBOR = (538, 574, 669, 584), (698, 574, 770, 584)
ROOF = (400, 192)
INK = (123, 68, 180)


def seed():
    story, raw = fixture()
    raw, _ = save_custom_verb(raw, SCAN_ID, LONG, 132, 192, ord("z"))
    raw, _ = save_custom_verb(raw, "ASCustomVerb1", CHECK, 248, 192, ord("v"))
    return story, raw


def verify(raw):
    for trigger, label, background in PLAN:
        fields = sequence_step_fields(raw, f"{ROOM}|{PANEL}|{trigger}", 0)
        assert fields == (VERB_PRESENTATION_KIND, None, None, "verb:" + SCAN_ID,
                          None, background, None, None, label), fields


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select
    from gradio_browser_v6_script_cache import choose_action

    story, raw = seed()
    source, saved = (output / name for name in ("source.studio.json", "authored.studio.json"))
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            try:
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                open_project(page, entry, width == 430)
                select(page, "native-room", ROOM)
                select(page, "native-hotspot", PANEL)
                for trigger, label, background in PLAN:
                    field = page.locator("#native-verb-background textarea")
                    if width == 1440:
                        select(page, "native-action-verb", trigger)
                        choose_action(page, VERB_PRESENTATION_KIND)
                        select(page, "native-action-target", LONG)
                        page.locator("#native-action-subtitle textarea").fill(label)
                        field.fill("" if background is None else str(background))
                        page.locator("#native-action-add").click()
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {trigger} [sonst/immer]")
                    text = f"Name: {label}"
                    if background is not None:
                        text += f", Texthintergrund: Palettenplatz {background}"
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(text)))
                    expect(field).to_have_value("" if background is None else str(background))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    verify(saved_raw)
                download_game(page, output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failed.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.close()
        app.close()
    assert (output / "game-1440.zip").read_bytes() == (output / "game-430.zip").read_bytes()


def observe(output, proc, color):
    def frame():
        assert proc.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def verb(button):
        if button in ("z", "v"):
            subprocess.run(["xdotool", "key", button], check=True, timeout=5)
        else:
            _click(*(VERBS[button] if isinstance(button, str) else button))
        time.sleep(.16)
        _click(*PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def count(image, rgb, rect):
        return sum(n for n, value in image.crop(rect).getcolors(2000) if close_rgb(value, rgb, 8))

    def wait(label, predicate):
        end = time.monotonic() + 10
        while time.monotonic() < end:
            image = frame()
            if predicate(image):
                image.save(output / f"{label}.png")
                return image
            time.sleep(.08)
        frame().save(output / f"{label}-missing.png")
        raise AssertionError(label)

    def signal(rgb):
        return lambda image: close_rgb(image.getpixel(ROOF), rgb, 10)

    ink = lambda image: count(image, INK, TAIL)
    target = lambda image: count(image, color, TAIL)
    long = wait("long-label", lambda image: ink(image) > 90)
    verb("Close")
    reference = wait("short-with-original-background", lambda image: ink(image) < 10)
    assert target(reference) < 10
    verb("LookAt")
    wait("long-label-again", lambda image: ink(image) > 90)
    verb("Open")
    drawn = wait("short-with-author-background", lambda image: ink(image) < 10 and target(image) > 150)
    assert count(long, INK, NEIGHBOR) == count(drawn, INK, NEIGHBOR)
    # The inventory down-arrow shares the first half of the short text's
    # hit row in this fixture. Click the part visibly to its right.
    assert drawn.getpixel((640, 560)) == reference.getpixel((640, 560))
    verb((496, 579))
    wait("short-label-still-clickable", signal(GREEN))
    verb("Pull")
    wait("neutral-before-key", signal(DARK))
    verb("z")
    wait("short-label-key", signal(GREEN))
    verb("v")
    wait("other-action-key", signal(CYAN))
    return {"pixels_before": target(reference), "pixels_after": target(drawn),
            "other_action_unchanged": True, "click_and_key_retained": True}


def native(output):
    archive = output / "game-430.zip"
    assert (output / "game-1440.zip").read_bytes() == archive.read_bytes()
    _, saved = parse_studio_project((output / "authored.studio.json").read_text())
    verify(saved)
    room = next(room for room in parse_document(saved).rooms if room.name == ROOM)
    game = output / "linked"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    observed = station(game, output / "redraw", game / "project.json",
                       service_check_only=True, service_observer=lambda folder, proc: observe(folder, proc, room.palette[COLOR]))
    assert observed["service_check_passed"]
    ends = station(game, output / "ends", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "action-text-background.json").write_text(json.dumps({
        "passed": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "both_endings_passed": True, "checkpoint_unchanged": True, **observed["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    (native if "--native" in sys.argv[2:] else browser)(output)
