"""Center a normal Studio action, reopen it, and replay the key and bitmap geometry."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from check_v6_action_room_image import DARK, GREEN, INK, SCAN, SCAN_ID
from check_v6_live_action_bar import download_game
from replay_station_cue_capture import VERBS
from test_v6_centered_custom_text_action import case

ROOF = (400, 192)
BITMAP = (432, 544, 464, 577)
OUTSIDE, INSIDE = (418, 550), (448, 550)
CENTER_INK = (123, 68, 180)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, select

    story, raw = case()
    source, authored = (output / name for name in ("source.studio.json", "authored.studio.json"))
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, authored)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)

            def tab(label):
                control = page.get_by_role("tab", name=label, exact=True)
                more = page.get_by_role("button", name="More tabs", exact=True)
                expect(control.or_(more).first).to_be_visible()
                if control.is_visible():
                    control.click()
                else:
                    more.click()
                    page.get_by_role("button", name=label, exact=True).click()
                expect(control).to_have_attribute("aria-selected", "true")

            try:
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(entry))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                tab("Projektübersicht")
                select(page, "studio-custom-verb-select", SCAN)
                expect(page.locator("#studio-custom-verb-label textarea")).to_have_value(SCAN)
                expect(page.locator("#studio-custom-verb-key textarea")).to_have_value("z")
                radio = page.get_by_role("radio", name="Mitte", exact=True)
                if width == 1440:
                    expect(page.get_by_role("radio", name="Linke Kante", exact=True)).to_be_checked()
                    radio.check()
                    page.locator("#studio-custom-verb-save").click()
                    expect(page.locator("#studio-custom-verb-status textarea")).to_have_value(
                        f"Spielaktion gespeichert: {SCAN}.")
                    download(page, "studio-project-save", "studio-project-download", authored)
                    saved_story, saved_raw = parse_studio_project(authored.read_text())
                    assert saved_story == story and parse_document(saved_raw) == parse_document(case(True)[1])
                expect(radio).to_be_checked()
                expect(page.locator('#studio-custom-verb-preview text[text-anchor="middle"]')).to_have_text(SCAN)
                tab("Native Interaktionsabläufe")
                download_game(page, output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failed.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.close()
        app.close()
    assert (output / "game-1440.zip").read_bytes() == (output / "game-430.zip").read_bytes()


def observe(output, process):
    def frame():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def verb(button):
        if button in ("x", "z"):
            subprocess.run(["xdotool", "key", button], check=True, timeout=5)
        else:
            point = (396, 565) if button == "Pull" else VERBS[button] if isinstance(button, str) else button
            _click(*point)
        time.sleep(.16)
        _click(*PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def signal(color):
        return lambda image: close_rgb(image.getpixel(ROOF), color, 10)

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

    def negative(action):
        verb(action)
        until = time.monotonic() + 1.4
        while time.monotonic() < until:
            assert signal(DARK)(frame()), f"Unexpected action accepted: {action}"
            time.sleep(.08)

    def bitmap_pix(image):
        return sum(count for count, value in image.crop(BITMAP).getcolors(1100) if close_rgb(value, INK, 8))

    # Exclude the in-fixture overlap with another stock text row.
    def glyph_edges(image):
        return {(x, y) for x in range(408, 466) for y in range(546, 564)
                if (x < 433 or x > 441) and close_rgb(image.getpixel((x, y)), CENTER_INK, 8)}

    def right_edge(image):
        return {(x, y) for x, y in glyph_edges(image) if x > 441}

    initial = wait("studio-centered-text", lambda image: len(right_edge(image)) >= 60 and
                   any(x < 433 for x, _ in glyph_edges(image)))
    edges = glyph_edges(initial)
    verb("LookAt")
    # Looking at the remote panel can walk first. Wait for the actor to
    # settle near it before probing whether the new shortcut dispatches.
    crop = (272, 255, 330, 350)
    stable = None
    samples = 0
    before = initial.crop(crop).tobytes()
    def arrived(image):
        nonlocal stable, samples
        pixels = image.crop(crop).tobytes()
        samples = samples + 1 if pixels == stable else 1
        stable = pixels
        return pixels != before and samples >= 6
    wait("actor-reached-status-panel", arrived)
    verb("x")
    wait("new-key-on-text", signal(GREEN))
    verb("Pull")
    wait("neutral-before-bitmap", signal(DARK))
    verb("Open")
    wait("icon-after-centered-text", lambda image: bitmap_pix(image) >= 500)
    negative(OUTSIDE)
    negative("z")
    verb(INSIDE)
    wait("visible-icon-click", signal(GREEN))
    verb("Pull")
    wait("neutral-before-visible-icon-key", signal(DARK))
    verb("x")
    wait("icon-uses-new-key", signal(GREEN))
    verb("Pull")
    wait("neutral-before-storing-slot", signal(DARK))

    # Close saves the icon in a menu set, tries to change an absent action,
    # waits, then restores that same slot and returns to the centered text.
    verb("Close")
    wait("saved-slot-not-recreated", lambda image: bitmap_pix(image) < 10 and len(right_edge(image)) < 25)
    wait("restored-original-center", lambda image: bitmap_pix(image) < 10 and glyph_edges(image) == edges)
    negative("z")
    verb("x")
    wait("restored-centered-text-uses-new-key", signal(GREEN))
    verb("Pull")
    wait("neutral-before-reusing-bank-key", signal(DARK))
    verb("Open")
    wait("icon-rebuilt-after-bank-restore", lambda image: bitmap_pix(image) >= 500)
    negative(OUTSIDE)
    negative("z")
    verb("x")
    wait("rebuild-uses-restored-bank-key", signal(GREEN))
    return {"outside_icon_ignored": OUTSIDE, "inside_icon_works": INSIDE, "old_key_not_active": "z",
            "changed_key_before_and_after_icon": "x", "center_restored": True, "menu_slot_preserved": True}


def native(output):
    archive = output / "game-430.zip"
    assert (output / "game-1440.zip").read_bytes() == archive.read_bytes()
    _, saved = parse_studio_project((output / "authored.studio.json").read_text())
    verb, = parse_document(saved).custom_verbs
    assert (verb.id, verb.centered, verb.key) == (SCAN_ID, True, ord("z"))
    game = output / "linked"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    observed = station(game, output / "geometry", game / "project.json",
                       service_check_only=True, service_observer=observe)
    assert observed["service_check_passed"]
    ends = station(game, output / "ends", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "centered-text-action.json").write_text(json.dumps({
        "passed": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "both_endings_passed": True, "checkpoint_unchanged": True, **observed["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    (native if "--native" in sys.argv[2:] else browser)(output)
