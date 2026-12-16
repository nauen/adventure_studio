"""Save a formerly rejected large puzzle in Chrome and play that exact native export."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.story import Item, Placement
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import author_exit_position, author_room_camera_plan, compose_story_project

ITEMS = ("Key", *(f"Seal{i:02d}" for i in range(1, 18)))
REQUIREMENTS = (ITEMS[1], ITEMS[0], *ITEMS[2:])
KEY_LABEL = "Seal 1 (Hafenhaus)"
CARRIED_LABELS = ("Schluessel (Hafenhaus)", *(f"Seal {i} (Hafenhaus)" for i in range(2, 18)))
MINI = Path(__file__).resolve().parents[1] / "examples/mini_story.json"
POSITION = {name: (76 + i % 6 * 28, 73 + i // 6 * 22) for i, name in enumerate(ITEMS)}


def project_fixture():
    story = parse_story_document(MINI.read_text())
    story = replace(story, items=(*story.items, *(Item(name, f"Seal {i}", "Untersuche das Siegel.",
                                                      "Harbor", keep_unreferenced=True)
                                                for i, name in enumerate(ITEMS[1:], 1))),
                    placements=tuple(Placement(name, *POSITION[name]) for name in ITEMS))
    raw = canonical_story_json(story)
    game = author_room_camera_plan(compose_story_project(raw), "Harbor", 80, 105, "set:160", True)
    game = author_exit_position(game, "Harbor", "Door", 256, 105)
    return canonical_studio_project(raw, game)


def author(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download

    output.mkdir(parents=True, exist_ok=True)
    source = output / "start.studio.json"
    saved = output / "large-puzzle.studio.json"
    source.write_text(project_fixture())
    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        browser = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, project in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            report = page.locator("#story-change-report textarea")
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda request: request.abort())
            def tab(name):
                target = page.get_by_role("tab", name=name, exact=True)
                if width == 430 and not target.is_visible():
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name=name, exact=True).click()
                else:
                    target.click()
                expect(target).to_have_attribute("aria-selected", "true")
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(project))
                expect(report).to_have_value("Gemeinsames Studio-Projekt geladen")
                tab("Rätsel")
                key = page.locator("#story-puzzle-key")
                carried = page.locator("#story-puzzle-carried")
                key_field = key.get_by_role("combobox")
                carried_field = carried.get_by_role("combobox")
                if width == 1440:
                    expect(key_field).to_have_value("Schluessel (Hafenhaus)")
                    key_field.click()
                    key.get_by_role("option", name=KEY_LABEL, exact=True).click()
                    expect(key_field).to_have_value(KEY_LABEL)
                    for label in CARRIED_LABELS:
                        carried_field.click()
                        carried_field.fill(label)
                        carried.get_by_role("option", name=label, exact=True).click()
                    page.get_by_role("button", name="Rätseländerung prüfen", exact=True).click()
                    expect(report).to_have_value(re.compile("VORSCHAU"))
                    page.get_by_role("button", name="Geprüfte Änderung jetzt übernehmen", exact=True).click()
                    expect(report).to_have_value(re.compile("ÜBERNOMMEN"))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    story, _ = parse_studio_project(saved.read_text())
                    assert parse_story_document(story).puzzles[0].requires == REQUIREMENTS
                expect(key_field).to_have_value(KEY_LABEL)
                for label in CARRIED_LABELS:
                    expect(carried.get_by_text(label, exact=True)).to_be_visible()
                extent = carried.bounding_box()
                assert extent and 0 <= extent["x"] < extent["x"] + extent["width"] <= width + 1
                tab("Native Interaktionsabläufe")
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert (output / "game-1440.zip").read_bytes() == (output / "game-430.zip").read_bytes()


def replay(output):
    from PIL import ImageGrab
    from adventure_studio.scumm_launch import close_rgb

    output.mkdir(parents=True, exist_ok=True)
    archive_path = output / "game-430.zip"
    assert archive_path.read_bytes() == (output / "game-1440.zip").read_bytes()
    game = (output / "exact-game").resolve()
    game.mkdir(exist_ok=True)
    with ZipFile(archive_path) as archive:
        for name in ("game-goal.json", "project.json", "story.json", "tentacle.000", "tentacle.001"):
            (game / name).write_bytes(archive.read(name))
    story = parse_story_document((game / "story.json").read_text())
    assert story.puzzles[0].requires == REQUIREMENTS
    scene = parse_document((game / "project.json").read_text()).rooms[0]
    objects = {h.id: h for h in scene.hotspots}
    assert {(objects[name].x, objects[name].y) for name in ITEMS} == set(POSITION.values())
    assert (objects["Door"].x, objects["Door"].y) == (256, 105)
    rule, = scene.use_rules
    assert (rule.item_id, *rule.requires_inventory) == REQUIREMENTS
    target = json.loads((game / "game-goal.json").read_text())
    assert target["room_id"] == "Cellar"
    # Camera fixed at center x=160. Read each exact hotspot region, so
    # duplicate inventory colors elsewhere cannot impersonate a pickup.
    def bounds(name):
        h = objects[name]
        return 192 + 2*h.x, 184 + 2*h.y, 192 + 2*(h.x+h.width), 184 + 2*(h.y+h.height)
    def center(name):
        x, y, right, bottom = bounds(name)
        return (x+right)//2, (y+bottom)//2
    def pixels(img, name, rgb):
        return sum(n for n, c in img.crop(bounds(name)).getcolors(maxcolors=1024)
                   if close_rgb(c, rgb, tolerance=6))
    def click(x, y):
        subprocess.run(["xdotool", "mousemove", str(x), str(y), "sleep", ".16", "click", "1"],
                       check=True, timeout=6)
    def capture(label):
        img = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        img.save(output / f"native-{label}.png")
        return img
    def wait(label, condition, seconds=18):
        end = time.monotonic() + seconds
        while time.monotonic() < end and proc.poll() is None:
            img = capture(label)
            if condition(img):
                return img
            time.sleep(.28)
        raise AssertionError(f"Native state not reached: {label}; ScummVM exit={proc.poll()}")
    border = {name: scene.palette[next(color for color in objects[name].sprite_pixels if color)]
              for name in ITEMS}
    closed, opened = (60, 220, 90), (50, 220, 220)
    acquired = []
    with (output / "scummvm.log").open("w") as log:
        proc = subprocess.Popen(["scummvm", f"--path={game}", f"--savepath={game}",
                                 f"--config={game / 'scummvm.ini'}", "tentacle"],
                                stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            wait("start", lambda img: pixels(img, "Door", closed) >= 70 and pixels(img, REQUIREMENTS[0], border[REQUIREMENTS[0]]) >= 70,
                 45)
            def pickup(name):
                wait("before-" + name, lambda img: pixels(img, name, border[name]) >= 60)
                click(328, 506)
                click(*center(name))
                wait("picked-" + name, lambda img: pixels(img, name, border[name]) < 15)
                acquired.append(name)
            def try_key(inventory_x=552):
                click(408, 506)
                click(inventory_x, 520)
                click(*center("Door"))
            for name in REQUIREMENTS[:-1]:
                pickup(name)
            try_key()
            time.sleep(3)
            blocked = capture("missing-last")
            assert pixels(blocked, ITEMS[-1], border[ITEMS[-1]]) >= 60
            assert pixels(blocked, "Door", closed) >= 70 and pixels(blocked, "Door", opened) < 10
            pickup(ITEMS[-1])
            try_key(632)  # The old key is now in the second inventory slot.
            time.sleep(3)
            blocked = capture("wrong-key")
            assert pixels(blocked, "Door", closed) >= 70 and pixels(blocked, "Door", opened) < 10
            try_key()
            wait("unlocked", lambda img: pixels(img, "Door", opened) >= 70)
            click(*center("Door"))
            wait("goal", lambda img: close_rgb(img.getpixel((700, 280)), tuple(target["fixture_probe_rgb"]),
                                              tolerance=10))
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)
    (output / "large-puzzle-proof.json").write_text(json.dumps({
        "picked_up": acquired, "used_item": REQUIREMENTS[0],
        "blocked_without_last": True, "old_key_blocked": True, "goal": target["room_id"],
        "archive_sha256": sha256(archive_path.read_bytes()).hexdigest(),
        "native_sha256": {file: sha256((game / file).read_bytes()).hexdigest()
                          for file in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": author, "native": replay}[sys.argv[1]](Path(sys.argv[2]))
