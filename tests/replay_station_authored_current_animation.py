"""Replay a native animation rule without inferring the slot from one sprite."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from replay_station_authored_animation_marker import click
from station_animation_marker_fixture import FRAME_COLORS, NEUTRAL_COLOR, RESULT_COLORS


def witness(output, proc):
    panel = PANELS["status"][2]
    screen = os.environ["DISPLAY"]
    ceiling, sprite = (400, 192), (640, 400)
    close, open_verb, pull, look = (232, 565), (230, 534), (402, 563), (337, 534)
    observed = {}

    def press(verb):
        click(verb)
        click(panel)

    def await_color(label, point, rgb):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            assert proc.poll() is None
            frame = ImageGrab.grab(xdisplay=screen)
            seen = frame.getpixel(point)
            if close_rgb(seen, rgb, 12):
                observed[label] = seen
                frame.save(output / (label + ".png"))
                return
            time.sleep(.045)
        raise AssertionError(f"Native current animation missing: {label}; observed {seen}")

    press(close)
    await_color("standing", ceiling, RESULT_COLORS[0])
    press(open_verb)
    await_color("gesture-started", ceiling, NEUTRAL_COLOR)
    await_color("first-costume-cell", sprite, FRAME_COLORS[0])
    press(close)
    await_color("first-cell-matches-gesture", ceiling, RESULT_COLORS[1])
    await_color("last-costume-cell", sprite, FRAME_COLORS[2])
    press(look)
    await_color("last-cell-ceiling-reset", ceiling, NEUTRAL_COLOR)
    press(close)
    await_color("last-cell-still-matches", ceiling, RESULT_COLORS[1])
    press(pull)
    await_color("stand-reselected", ceiling, NEUTRAL_COLOR)
    press(close)
    await_color("different-slot-no-longer-matches", ceiling, RESULT_COLORS[0])
    return observed

def run(output):
    report = json.loads((output / "browser-current-animation.json").read_text())
    game = output / "game"
    game.mkdir(exist_ok=True)
    archive = output / "adventure.zip"
    assert report["passed"] and report["mobile_identical"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    assert archive.read_bytes() == (output / "mobile.zip").read_bytes()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest() for name in
            ("tentacle.000", "tentacle.001")} == report["linked_sha256"]
    checked = play_station(game, output / "active-animation", game / "project.json",
                           service_check_only=True, service_observer=witness)
    assert checked["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-current-animation.json").write_text(json.dumps({
        **report, "active_slot_witness": checked["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
