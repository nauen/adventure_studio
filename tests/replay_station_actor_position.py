"""Observe both real coordinate comparisons on the ordinary Chrome export."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import actor_color_component
from adventure_studio.scumm_station_probe import ACTORS, PANELS, _click, _measure, run as play_station

CLOSE, OPEN, PULL = (240, 562), (230, 534), (414, 562)
REGION = (470, 244, 566, 298)
MARKERS = {
    "x-high": (48, 250, 240), "x-low": (250, 48, 96),
    "y-high": (192, 96, 250), "y-low": (255, 192, 96),
}


def observe(output, process):
    robot_rgb = ACTORS["robot"][0]
    alarm, status = PANELS["alarm"][2], PANELS["status"][2]
    frames = []
    starting_center = None

    def snapshot():
        assert process.poll() is None, "ScummVM exited during this observer"
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        area, center = actor_color_component(image, (192, 315, 832, 451), robot_rgb, 18)
        marks = {name: _measure(image, REGION, rgb)[0] for name, rgb in MARKERS.items()}
        return image, area, center, marks

    def require(label, position, color=None):
        nonlocal starting_center
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline:
            image, area, center, marks = snapshot()
            if starting_center is None and center and abs((center[0] - 192) / 2 - 288) < 1 and area >= 500:
                starting_center = center
            actual = ((center[0] - 192) / 2, 135 + (center[1] - starting_center[1]) / 2) if center and starting_center else None
            frames.append((label, actual, marks))
            same_pose = actual and max(abs(actual[i] - position[i]) for i in range(2)) <= 1
            right_marker = (all(count < 10 for count in marks.values()) if not color else
                            marks[color] >= 40 and all(count < 10 for name, count in marks.items() if name != color))
            if area >= 500 and same_pose and right_marker:
                image.save(output / f"native-position-{label}.png")
                return actual
            time.sleep(.045)
        image.save(output / f"native-position-{label}-last.png")
        raise AssertionError(f"{label}: expected {position} / {color}, observed {actual} / {marks}")

    def activate(verb, point):
        _click(*verb)
        time.sleep(.18)
        _click(*point)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    try:
        require("initial", (288, 135))
        stages = []
        for label, point, side, move in (
                ("above", (288, 135), "high", None),
                ("exact", (220, 116), "high", OPEN),
                ("below", (100, 96), "low", PULL)):
            if move:
                activate(move, alarm)
                require(f"{label}-move", point, "y-high")
            activate(CLOSE, status)
            x_position = require(f"{label}-x", point, f"x-{side}")
            activate(CLOSE, alarm)
            y_position = require(f"{label}-y", point, f"y-{side}")
            stages.append({"label": label, "x_position": x_position, "y_position": y_position})
        return stages
    finally:
        (output / "native-position-frames.json").write_text(json.dumps(frames, indent=2) + "\n")


def run(evidence):
    browser = json.loads((evidence / "browser-actor-position.json").read_text())
    saved = evidence / "station-actor-position.studio.json"
    assert browser["passed"] and sha256(saved.read_bytes()).hexdigest() == browser["saved_sha256"]
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in (*names, "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    linked = {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    assert linked == browser["linked_sha256"]
    check = play_station(game, evidence / "motion", game / "project.json",
                         service_observer=observe, service_check_only=True)
    assert check["service_check_passed"]
    original = play_station(game, evidence / "native", game / "project.json")
    endings = [original.get("normal_native_ending_exit_code"), original.get("loaded_native_ending_exit_code")]
    assert original["passed"] and endings == [0, 0]
    (evidence / "native-actor-position.json").write_text(json.dumps({
        "passed": True, "linked_sha256": linked, "ending_exit_codes": endings,
        "stages": check["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
