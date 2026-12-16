"""Prove the existing COST init animation from Chrome and exact native playback."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageGrab

from adventure_studio.scumm_project import ACTOR_COSTUME_CHANGE_KIND, parse_document
from adventure_studio.scumm_station_probe import PANELS, color_mask, in_room, observation, run as play_station
from adventure_studio.studio_actors import add_costume_frame, set_costume_animation
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from calibrate_v6_costume_preload import (
    ACTOR, CHANGE_PANEL, COAT_COLOR, COSTUME, ORANGE, ROBOT_REGION, ROOM, TECH_REGION, BLUE,
    control_project,
)


POSE = "VisorClosed"
VISOR_COLOR = (57, 237, 82)
DIRECTIONS = ("N", "E", "S", "W")


def seed(folder):
    story, raw = control_project(folder)
    document = parse_document(raw)
    original = next(actor.costume for actor in document.actors if actor.id == ACTOR)
    with Image.open(folder / "maintenance-coat.png") as original_pose:
        altered = original_pose.convert("RGBA")
    ImageDraw.Draw(altered).rectangle((2, 10, 21, 25), fill=(*VISOR_COLOR, 255))
    path = folder / "visor-closed.png"
    altered.save(path)
    raw = add_costume_frame(raw, COSTUME, str(path), POSE)
    raw = append_sequence_step(raw, ROOM, CHANGE_PANEL, "Close",
                               ACTOR_COSTUME_CHANGE_KIND, ACTOR, None, original, None)
    return story, raw


def expected(raw):
    costume = next(item for item in parse_document(raw).costumes if item.name == COSTUME)
    init = next(animation for animation in costume.animations if animation.name == "init")
    for direction in DIRECTIONS:
        track = next(item for item in init.directions if item.direction == direction)
        raw = set_costume_animation(raw, COSTUME, "init", init.index, direction, POSE, track.loop)
    return parse_document(raw)


def author(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import select, download

    output.mkdir(parents=True, exist_ok=True)
    source, saved = (output / name for name in ("seed.studio.json", "saved.studio.json"))
    with TemporaryDirectory() as work:
        story, raw = seed(Path(work))
    source.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    initial_story, original = parse_studio_project(source.read_text())
    target = expected(original)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            def field(id):
                return page.locator(f"#{id} :is(input,textarea)").first
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
                tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                more = page.get_by_role("button", name="More tabs", exact=True)
                expect(tab.or_(more).first).to_be_visible()
                if not tab.is_visible():
                    more.click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    tab.click()
                expect(tab).to_have_attribute("aria-selected", "true")
                select(page, "native-costume-select", COSTUME)
                select(page, "native-timeline-animation", "init")
                for direction in DIRECTIONS:
                    select(page, "native-animation-direction", direction)
                    expect(field("native-animation-name")).to_have_value("init")
                    expect(field("native-animation-index")).to_have_value("4")
                    box = field("native-animation-commands")
                    if width == 1440:
                        expect(box).to_have_value("Pose0")
                        box.fill(POSE)
                        box.press("Tab")
                        page.locator("#native-animation-save").click()
                        expect(field("native-project-report")).to_have_value(
                            f"Kostümebene body: init / {direction} gespeichert.")
                    expect(box).to_have_value(POSE)
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    stored_story, stored_raw = parse_studio_project(saved.read_text())
                    assert stored_story == initial_story and parse_document(stored_raw) == target
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    archive = output / "game-430.zip"
    assert archive.read_bytes() == (output / "game-1440.zip").read_bytes()
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(
            compose_story_project(initial_story, stored_raw))
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-costume-init.json").write_text(json.dumps({
        "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
        "mobile_export_identical": True,
    }, indent=2) + "\n")


def observe(output, process):
    def snap(label, color):
        until = time.monotonic() + 10
        while time.monotonic() < until and process.poll() is None:
            img = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if color_mask(img, TECH_REGION, color, 12).histogram()[255] >= 800:
                img.save(output / f"scummvm-{label}.png")
                assert in_room(observation(output, label), "service")
                return img
            time.sleep(.10)
        img.save(output / f"scummvm-{label}-failure.png")
        raise AssertionError(f"Different or absent costume at the technician: {label}")

    def activate(x, y):
        subprocess.run(["xdotool", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
                        "sleep", ".25", "mousemove", *map(str, PANELS["status"][2]),
                        "sleep", ".15", "click", "1", "sleep", ".15", "mousemove", "813", "232"],
                       check=True, timeout=8)

    before = snap("original-coat", ORANGE)
    activate(414, 562)  # Pull – equip the existing MaintenanceCoat.
    closed = snap("costume-initialized", VISOR_COLOR)
    assert color_mask(closed, TECH_REGION, COAT_COLOR, 12).histogram()[255] < 20
    activate(232, 565)  # Close – restore the original costume's initial animation.
    restored = snap("original-coat-restored", ORANGE)
    assert color_mask(restored, TECH_REGION, VISOR_COLOR, 12).histogram()[255] < 20
    activate(414, 562)
    repeated = snap("costume-initialized-again", VISOR_COLOR)
    for img in (before, closed, restored, repeated):
        assert color_mask(img, ROBOT_REGION, BLUE, 12).histogram()[255] >= 800
        assert img.crop(ROBOT_REGION).tobytes() == before.crop(ROBOT_REGION).tobytes()
    return {"init_pose_reached_twice": True, "ordinary_costume_restored": True, "other_actor_unchanged": True}


def native(output):
    browser = json.loads((output / "browser-costume-init.json").read_text())
    archive = output / "game-430.zip"
    assert browser["passed"] and browser["mobile_export_identical"]
    assert sha256(archive.read_bytes()).hexdigest() == browser["archive_sha256"]
    assert sha256((output / "saved.studio.json").read_bytes()).hexdigest() == browser["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in browser["linked_sha256"]} == browser["linked_sha256"]
    route = play_station(game, output / "runtime", game / "project.json",
                         post_alarm_observer=observe, post_alarm_check_only=True)
    assert route["post_alarm_check_passed"]
    (output / "native-costume-init.json").write_text(json.dumps({
        **browser, **route["post_alarm_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"author": author, "native": native}[sys.argv[1]](Path(sys.argv[2]))
