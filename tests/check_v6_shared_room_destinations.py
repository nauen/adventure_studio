"""Two Lighthouse doors use one destination assigned in the regular editor."""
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

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    REMAP_SHARED_ROOM_ROUTE_KIND, append_sequence_step, assign_shared_room_route,
    compose_story_project, save_shared_room_route,
)
from examples.build_lighthouse import EXAMPLE, author_project

LABEL = "Werkstattweg"
DOORS = (("Harbor", "Door"), ("MachineRoom", "Back3"))
SWITCHES = (("Workshop", "Back2", "Pull", "LanternRoom"),
            ("LanternRoom", "Back4", "Open", "Workshop"))
LINKED = ("tentacle.000", "tentacle.001", "project.json")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, select

    output.mkdir(parents=True, exist_ok=True)
    seed, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "route.studio.json", "desktop.zip", "adventure.zip")
    )
    with TemporaryDirectory() as work:
        native = author_project(EXAMPLE.read_text(), Path(work))
    seed.write_text(native)
    story, raw = parse_studio_project(native)
    expected, route = save_shared_room_route(raw, None, LABEL, "Workshop")
    for room, door in DOORS:
        expected = assign_shared_room_route(expected, room, door, route)
    for room, door, verb, target in SWITCHES:
        expected = append_sequence_step(expected, room, door, verb, REMAP_SHARED_ROOM_ROUTE_KIND,
                                        route, None, target, None)

    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True,
                                 executable_path=os.environ.get("TEST_CHROME_PATH"), args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, source, archive in ((1440, seed, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda request: request.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    tab.click()
                expect(tab).to_have_attribute("aria-selected", "true")
                panel = page.locator("#native-room-workspace")
                if not page.locator("#studio-shared-route-label :is(input,textarea)").is_visible():
                    panel.locator("button.label-wrap").click()
                if width == 1440:
                    label = page.locator("#studio-shared-route-label :is(input,textarea)")
                    expect(label).to_be_visible()
                    select(page, "studio-shared-route-start", "Workshop")
                    label.fill(LABEL)
                    label.press("Tab")
                    expect(label).to_have_value(LABEL)
                    page.locator("#studio-shared-route-save").click()
                    expect(page.locator("#native-project-report :is(input,textarea)")).to_have_value("Gemeinsames Raumziel gespeichert.")
                    expect(page.locator("#studio-shared-route-select [role=combobox]")).to_have_value(LABEL)
                for room, door in DOORS:
                    select(page, "native-room", room)
                    select(page, "native-hotspot", door)
                    if width == 1440:
                        select(page, "studio-shared-route-door", LABEL)
                        page.locator("#studio-shared-route-assign").click()
                        expect(page.locator("#native-project-report :is(input,textarea)")).to_have_value("Raumziel für diesen Ausgang gespeichert.")
                    expect(page.locator("#studio-shared-route-door [role=combobox]")).to_have_value(LABEL)
                for room, door, verb, target in SWITCHES:
                    select(page, "native-room", room)
                    select(page, "native-hotspot", door)
                    if width == 1440:
                        select(page, "native-action-verb", verb)
                        select(page, "native-action-kind", REMAP_SHARED_ROOM_ROUTE_KIND)
                        select(page, "native-action-actor", LABEL)
                        select(page, "native-action-target", target)
                        page.locator("#native-action-add").click()
                    select(page, "native-condition-sequence", f"{room} / {door} / {verb} [sonst/immer]")
                    expect(page.locator("#native-action-steps textarea")).to_have_value(
                        re.compile(f"Raumziel {LABEL} → {target}"))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, native = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(native) == parse_document(expected)
                download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as data:
        assert parse_document(data.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {path: sha256(data.read(path)).hexdigest() for path in LINKED}
    (output / "browser-route.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": files, "archive_sha256": digest(mobile),
        "saved_sha256": digest(saved),
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import ImageGrab
    from adventure_studio.scumm_dialogue_probe import _click, _walk_click
    from adventure_studio.scumm_launch import close_rgb, open_door_center

    def frame():
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def parked():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def await_room(label, color, origin, point):
        start = time.monotonic()
        attempt = 1
        _walk_click(*point)
        parked()
        while process.poll() is None and time.monotonic() - start < 16:
            seen = frame()
            pixel = seen.getpixel((700, 280))
            if close_rgb(pixel, color):
                seen.save(output / ("scummvm-" + label + ".png"))
                time.sleep(.85)
                return
            if attempt < 3 and time.monotonic() - start >= 4 * attempt and close_rgb(pixel, origin):
                seen.save(output / f"scummvm-{label}-before-retry-{attempt}.png")
                _walk_click(*point)
                parked()
                attempt += 1
            time.sleep(.1)
        seen = frame()
        seen.save(output / f"scummvm-{label}-missing.png")
        raise AssertionError(f"Native room not reached: {label}; observed {seen.getpixel((700, 280))}")

    def command(verb, label, point=(448, 400)):
        _click(*verb)
        time.sleep(.25)
        _click(*point)
        parked()
        time.sleep(1.05)
        frame().save(output / f"scummvm-{label}.png")

    harbor, workshop = (70, 130, 190), (120, 70, 180)
    machine, lantern = (80, 95, 115), (40, 45, 75)
    back = (448, 400)
    command((399, 552), "route-after-remap")  # Pull Workshop Back2 switches the shared doors.
    await_room("route-harbor-return", harbor, workshop, back)
    await_room("route-harbor-door-to-lantern", lantern, harbor,
               open_door_center(output, "route-harbor-return"))
    await_room("route-machine-return", machine, lantern, back)
    await_room("route-machine-door-to-lantern", lantern, machine, back)
    command((230, 534), "route-after-reset")
    await_room("route-machine-after-restore", machine, lantern, back)
    await_room("route-workshop-restored", workshop, machine, back)
    return {"first_door_remapped": True, "second_door_remapped": True, "fixed_returns_unchanged": True, "restored": True}


def native(output):
    from adventure_studio.scumm_dialogue_probe import run as play_lighthouse

    proof = json.loads((output / "browser-route.json").read_text())
    archive, saved, desktop = (output / name for name in ("adventure.zip", "route.studio.json", "desktop.zip"))
    assert digest(archive) == digest(desktop) == proof["archive_sha256"]
    assert digest(saved) == proof["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == proof["linked_sha256"]
    route = play_lighthouse(game, output / "gameplay", reward_rgb=(255, 220, 75),
                           bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                           workshop_observer=observe)
    endings = [route.get("uninterrupted_native_ending_exit_code"), route.get("loaded_native_ending_exit_code")]
    assert route["passed"] and endings == [0, 0]
    (output / "native-route.json").write_text(json.dumps({
        **proof, **route["workshop_action_observation"], "ending_exit_codes": endings,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
