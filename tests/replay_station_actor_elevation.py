"""Observe the unchanged horizontal geometry and each authored character height."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import ACTORS, PANELS, close_rgb, run as play_station
from replay_station_authored_animation_marker import click


ROBOT_REGION = (730, 340, 817, 471)
VERBS = {"Open": (230, 534, 24), "Pull": (399, 552, -8), "Close": (232, 565, 0)}
NOTICES = {24: (428, 287, 692, 320), -8: (428, 329, 692, 370)}


def observe(output, process):
    def screenshot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def parked():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def geometry(image):
        x0, y0, x1, y1 = ROBOT_REGION
        pixel = image.load()
        pts = [(x, y) for y in range(y0, y1) for x in range(x0, x1)
               if close_rgb(pixel[x, y], ACTORS["robot"][0], 14)]
        assert pts, "Native Robot costume is not visible"
        return (min(x for x, _ in pts), min(y for _, y in pts),
                max(x for x, _ in pts), max(y for _, y in pts), len(pts))

    def notice_pixels(reference, frame, region):
        diff = ImageChops.difference(reference.crop(region), frame.crop(region))
        return sum(diff.convert("L").histogram()[20:])

    def observe_height_guard(reference, verb, height):
        restored = NOTICES[height]
        other = next(region for value, region in NOTICES.items() if value != height)
        click((335, 534))
        click(PANELS["status"][2])
        parked()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            frame = screenshot()
            count = notice_pixels(reference, frame, restored)
            if count >= 100:
                assert notice_pixels(reference, frame, other) < 30, "The wrong height condition also responded"
                frame.save(output / f"height-{verb.lower()}-guard.png")
                break
            time.sleep(.06)
        else:
            frame.save(output / f"height-{verb.lower()}-guard-missing.png")
            raise AssertionError(f"Native LookAt did not react to height {height}")
        while time.monotonic() < deadline:
            if notice_pixels(reference, screenshot(), restored) < 20:
                return count
            time.sleep(.06)
        raise AssertionError("Previous height notice has not cleared")

    parked()
    time.sleep(.5)
    origin = screenshot()
    origin.save(output / "height-baseline.png")
    before = geometry(origin)
    assert before[4] >= 600
    marks = {}
    for verb, (x, y, height) in VERBS.items():
        click((x, y))
        click(PANELS["status"][2])
        parked()
        deadline = time.monotonic() + 10
        expected = (before[0], before[1]-2*height, before[2], before[3]-2*height, before[4])
        while time.monotonic() < deadline:
            frame = screenshot()
            actual = geometry(frame)
            if actual == expected:
                frame.save(output / f"height-{verb.lower()}.png")
                marks[verb] = {"height": height, "rendered_bounds_and_pixels": actual}
                if height in NOTICES:
                    marks[verb]["matching_native_condition_caption_pixels"] = observe_height_guard(frame, verb, height)
                break
            time.sleep(.08)
        else:
            frame.save(output / f"height-{verb.lower()}-missing.png")
            raise AssertionError(f"{verb} expected {expected}; observed {actual}")
    return {"original_bounds_and_pixels": before, "states": marks}


def play(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-actor-elevation.studio.json"
    report = json.loads((browser / "browser-actor-elevation.json").read_text())
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == report["linked_sha256"]
    service = play_station(game, output / "elevation", game / "project.json",
                           service_check_only=True, service_observer=observe)
    assert service["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-actor-elevation.json").write_text(json.dumps({
        **report, "marks": service["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
