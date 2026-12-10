"""Write the normal Studio banner result and observe it in a real Station 7."""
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

from PIL import ImageChops, ImageGrab
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import MODAL_TEXT_KIND, ROOM_NOTICE_KIND
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project, select
from gradio_browser_v6_script_cache import choose_action
from replay_station_authored_animation_marker import click
from replay_station_modal_message import BODY, FOLLOW_UP

ROOM, PANEL = "Service", "StatusPanel"
VAR, BANNER = "Confirmation", "CONFIRM TERMINAL"
FIRST, FOLLOW = "Bestätigung.*" + VAR, "RESULT \\[Confirmation\\]"
NAME = ROOM + " / " + PANEL + " / Close [sonst/immer]"


def author(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, desktop, mobile = (output / name for name in
                                     ("seed.studio.json", "response.studio.json", "adventure.zip", "mobile.zip"))
    with TemporaryDirectory() as work:
        seed.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start, archive in ((1440, seed, desktop), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, start, width == 430)
                select(page, "native-hotspot", PANEL)
                steps = page.locator("#native-action-steps textarea")
                message = page.locator("#native-notice-text textarea")
                target = page.locator("#native-action-target input")
                if width == 1440:
                    select(page, "native-action-verb", "Close")
                    choose_action(page, MODAL_TEXT_KIND)
                    expect(target).to_be_visible()
                    message.fill(BANNER)
                    target.fill(VAR)
                    target.press("Enter")
                    page.locator("#native-action-add").click()
                    expect(steps).to_have_value(re.compile(FIRST))
                    choose_action(page, ROOM_NOTICE_KIND)
                    message.fill("RESULT ")
                    select(page, "native-notice-value", VAR)
                    page.locator("#native-notice-x input").fill("120")
                    page.locator("#native-notice-y input").fill("28")
                    page.locator("#native-action-add").click()
                    expect(steps).to_have_value(re.compile(FOLLOW))
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    select(page, "native-condition-sequence", NAME)
                    expect(steps).to_have_value(re.compile(FIRST))
                    selector = page.locator("#native-action-step-pick")
                    selector.get_by_role("combobox").click()
                    selector.get_by_role("option", name=re.compile(FIRST)).click()
                    expect(target).to_have_value(VAR)
                    expect(message).to_have_value(BANNER)
                    bounds = target.bounding_box()
                    assert bounds and bounds["x"] + bounds["width"] <= width + 1
                download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"response-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    assert desktop.read_bytes() == mobile.read_bytes()
    _, raw = parse_studio_project(saved.read_text())
    with ZipFile(desktop) as bundle:
        doc = parse_document(bundle.read("project.json").decode())
        for check in (doc, parse_document(raw)):
            modal, result = next(s.steps for s in check.interaction_sequences if
                                 (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Close"))
            assert modal.response_name == VAR and result.value_name == VAR
        linked = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-modal-response.json").write_text(json.dumps({
        "passed": True, "export": sha256(desktop.read_bytes()).hexdigest(),
        "linked_sha256": linked, "mobile_identical": True,
    }, indent=2) + "\n")


def observe(path, process):
    def frame():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def change(a, b):
        return ImageChops.difference(a.crop(FOLLOW_UP), b.crop(FOLLOW_UP)).convert("L")

    def color_count(img):
        return sum(r > 220 and g > 175 and b < 115 for r, g, b in img.crop(BODY).getdata())

    def await_frame(test, label):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            candidate = frame()
            if test(candidate):
                candidate.save(path / f"{label}.png")
                return candidate
            time.sleep(.045)
        raise AssertionError(f"Native response state was not observed: {label}")

    results = {}
    for key in ("Return", "Escape", "n"):
        baseline = frame()
        click((232, 565))
        click(PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
        await_frame(lambda f: color_count(f) >= 100, f"before-{key}")
        subprocess.run(["xdotool", "key", key], check=True, timeout=5)
        response = await_frame(lambda f: color_count(f) < 10 and
                               sum(change(baseline, f).histogram()[20:]) >= 80, f"after-{key}")
        ink = change(baseline, response).point(lambda i: 255 if i >= 20 else 0)
        results[key] = sha256(ink.tobytes()).hexdigest()
        await_frame(lambda f: sum(change(baseline, f).histogram()[20:]) < 30, f"cleared-{key}")
    assert len(set(results.values())) == 3, results
    return results


def native(output):
    browser = json.loads((output / "browser-modal-response.json").read_text())
    archive = output / "adventure.zip"
    assert browser["passed"] and browser["mobile_identical"]
    assert sha256(archive.read_bytes()).hexdigest() == browser["export"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest() for name in
            ("tentacle.000", "tentacle.001")} == browser["linked_sha256"]
    proof = play_station(game, output / "response", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert proof["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-modal-response.json").write_text(json.dumps({
        **browser, "key_result_masks": proof["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"author": author, "native": native}[sys.argv[1]](Path(sys.argv[2]))
