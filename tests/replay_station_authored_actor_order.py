"""Compare the overlap in the exact Studio download in unmodified ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from replay_station_authored_animation_marker import click

VERBS = {"Open": (230, 534), "Pull": (399, 552), "Close": (232, 565)}
COLORS = ((230, 120, 45), (85, 195, 220))
WITNESS = (320, 365, 430, 465)
WALL_CONTROL = (448, 365, 576, 440)


def observe(output, process):
    def wait(verb, label, predicate):
        click(VERBS[verb])
        click(PANELS["status"][2])
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline:
            assert process.poll() is None, "ScummVM stopped before drawing the actors"
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            pixels = tuple(frame.crop(WITNESS).getdata())
            counts = tuple(sum(close_rgb(pixel, color, 12) for pixel in pixels) for color in COLORS)
            if predicate(counts):
                frame.save(output / f"{label}.png")
                return frame, counts
            time.sleep(.08)
        frame.save(output / f"{label}-not-observed.png")
        raise AssertionError(f"{label}: last foreground pixel counts {counts}")

    baseline, before = wait("Open", "robot-in-front", lambda n: min(n) > 40 and n[1] > n[0] + 45)
    changed, middle = wait("Pull", "technician-in-front", lambda n: n[0] > before[0] + 45 and n[1] < before[1] - 45)
    restored, after = wait("Close", "normal-order-restored", lambda n: n == before)
    assert ImageChops.difference(baseline.crop(WITNESS), restored.crop(WITNESS)).getbbox() is None
    wall = baseline.crop(WALL_CONTROL)
    for frame in (changed, restored):
        assert ImageChops.difference(wall, frame.crop(WALL_CONTROL)).getbbox() is None
    return {"foreground_pixels_before": before, "foreground_pixels_swapped": middle,
            "foreground_pixels_restored": after, "wall_region_unchanged": True}


def run(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    report = json.loads((browser / "browser-actor-order.json").read_text())
    archive = browser / "adventure.zip"
    saved = browser / "station-actor-order.studio.json"
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest() for name in (
        "tentacle.000", "tentacle.001")} == report["linked_sha256"]
    order = play_station(game, output / "foreground", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert order["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-actor-order.json").write_text(json.dumps({
        **report, **order["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
