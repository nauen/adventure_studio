"""Normal Studio authoring and native proof of summoning a figure to a moving landmark."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_walk_target import PLACE_OBJECT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from check_v6_actor_at_room_point import LINKED, sha
from examples.build_station import EXAMPLE, author_project

ROOM, ORIGIN, PANEL, TARGET = "Service", "Reactor", "AlarmPanel", "Back2"
FIGURE, LABEL = "Courier", "Kurier"
NEW_X, NEW_Y = 168, 104
MOVE_PANEL = "StatusPanel"


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    original = parse_document(raw)
    robot = next(actor for actor in original.actors if actor.id == "SpeakerRobot")
    courier = replace(robot, id=FIGURE, display_name=LABEL, room=ORIGIN, x=48, y=85,
                      talk_hotspot=None, initial_zclip=0)
    seed = canonical_json(replace(original, actors=(*original.actors, courier)))
    seed = append_sequence_step(seed, ROOM, MOVE_PANEL, "LookAt", "Objekt versetzen",
                                None, None, TARGET, None, NEW_X, NEW_Y)
    expected = append_sequence_step(seed, ROOM, PANEL, "LookAt", PLACE_OBJECT_KIND,
                                    FIGURE, None, TARGET, None)
    return story, seed, expected


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw, expected = fixture()
    seed, saved = (output / name for name in ("seed.studio.json", "arrival.studio.json"))
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True,
                                 executable_path=os.environ.get("TEST_CHROME_PATH"),
                                 args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, source, name in ((1440, seed, "desktop.zip"), (430, saved, "adventure.zip")):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                select(page, "native-hotspot", PANEL)
                if width == 1440:
                    select(page, "native-action-verb", "LookAt")
                    select(page, "native-action-kind", PLACE_OBJECT_KIND)
                    select(page, "native-action-actor", FIGURE)
                    select(page, "native-action-target", "back")
                    page.locator("#native-action-add").click()
                else:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / LookAt [sonst/immer]")
                expect(page.locator("#native-action-steps textarea")).to_have_value(
                    re.compile(r"Courier bei Back2 platzieren"))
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
    (output / "browser-arrival.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": files, "archive_sha256": sha(archive), "saved_sha256": sha(saved),
        "figure": FIGURE, "origin_room": ORIGIN, "destination_room": ROOM, "target": TARGET,
    }, indent=2) + "\n")


def observer(output, process):
    from PIL import ImageGrab
    from adventure_studio.scumm_station_probe import ACTORS, PANELS, _measure, _measure_actor
    from adventure_studio.scumm_dialogue_probe import _click as click, _run
    from replay_station_authored_walk_targets import LOOK_AT

    def use(position):
        click(*LOOK_AT)
        time.sleep(.18)
        click(*position)
        _run(["xdotool", "mousemove", "813", "232"], timeout=5)

    color = ACTORS["robot"][0]
    # The original robot at x288 is excluded; the duplicate costume lets
    # us track the arriving figure in this separate part of the room.
    region = (192, 300, 610, 455)
    anchors = {16: (192, 300, 256, 455), NEW_X: (496, 300, 560, 455)}
    control = (728, 384, 808, 455)

    def verify(label, x=None):
        end = time.monotonic() + 10
        stable = 0
        while time.monotonic() < end:
            assert process.poll() is None
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            count, found = _measure_actor(frame, anchors.get(x, region), color)
            present = _measure_actor(frame, control, color)[0] >= 100
            if x is None:
                # The room decor has a small matching-color component at x52.
                # Neither landing area may contain any such component.
                okay = count < 100 and all(_measure_actor(frame, box, color)[0] == 0 for box in anchors.values())
            else:
                okay = count >= 100 and found is not None and abs(found - x) <= 6
            okay = okay and present
            stable = stable + 1 if okay else 0
            if stable >= 5:
                frame.save(output / f"{label}.png")
                return None if x is None else found
            time.sleep(.08)
        frame.save(output / f"{label}-failure.png")
        raise AssertionError(f"{label}: expected {x}; got {found} with {count} matching pixels")

    before = verify("courier-in-other-room")
    use(PANELS["alarm"][2])
    original = verify("courier-at-original-landmark", 16)
    use(PANELS["status"][2])
    end = time.monotonic() + 8
    while time.monotonic() < end:
        frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        old = _measure(frame, (224, 384, 255, 415), (57, 222, 90))[0]
        moved = _measure(frame, (528, 392, 560, 424), (57, 222, 90))[0]
        if old < 10 and moved >= 500:
            frame.save(output / "landmark-moved.png")
            break
        time.sleep(.08)
    else:
        frame.save(output / "landmark-move-failure.png")
        raise AssertionError(f"Native landmark movement was not visible ({old=}, {moved=})")
    # Waiting at the original point distinguishes relocating the object
    # from relocating its visitor as a side effect.
    still = verify("moving-landmark-alone-leaves-courier", 16)
    use(PANELS["alarm"][2])
    moved = verify("same-action-at-relocated-landmark", NEW_X)
    return {"before": before, "original_x": original, "before_second_arrival": still, "relocated_x": moved}


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-arrival.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "arrival.studio.json", "desktop.zip"))
    assert sha(archive) == sha(desktop) == meta["archive_sha256"] and sha(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha(game / name) for name in LINKED} == meta["linked_sha256"]
    watched = play_station(game, output / "arrivals", game / "project.json",
                           service_check_only=True, service_observer=observer)
    assert watched["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-arrival.json").write_text(json.dumps({
        **meta, **watched["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
