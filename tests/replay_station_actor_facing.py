"""Verify the live direction and branch on the exact browser-authored game."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import ACTORS, _click, _measure, _measure_actor, run as play_station
from station_actor_direction_artwork import DIRECTION_COLOR
from station_actor_direction_visual_rehearsal import TURNS

BRANCH_COLOR = {"W": (250, 48, 96), "E": (48, 250, 240), "N": (115, 121, 131)}
REGION = (470, 244, 566, 298)
CLOSE, DOOR = (240, 562), (800, 400)


def observe(output, process):
    robot_rgb, roi, origin, _ = ACTORS["robot"]
    samples = []

    def wait(direction, expected, label, stable=0.0):
        deadline = time.monotonic() + 6
        matching_since = None
        while time.monotonic() < deadline:
            assert process.poll() is None
            im = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            pixels, x = _measure_actor(im, roi, robot_rgb)
            worn = {name: _measure(im, (740, 410, 791, 445), rgb)[0]
                    for name, rgb in DIRECTION_COLOR.items()}
            markers = {name: _measure(im, REGION, rgb)[0] for name, rgb in BRANCH_COLOR.items()}
            if (pixels >= 500 and x is not None and abs(x-origin) <= 1
                    and worn[direction] >= 32 and all(v < 8 for k,v in worn.items() if k != direction)
                    and markers[expected] >= 40 and all(v < 10 for k,v in markers.items() if k != expected)):
                now = time.monotonic()
                matching_since = now if matching_since is None else matching_since
                if now - matching_since >= stable:
                    im.save(output / f"native-facing-{label}.png")
                    samples.append({"direction":direction, "x":x, "costume":worn, "response":markers})
                    return
            else:
                matching_since = None
            time.sleep(.045)
        im.save(output / f"native-facing-{label}-last.png")
        raise AssertionError(f"{label}: actual {x}, costume {worn}, response {markers}")

    def activate(verb, point):
        _click(*verb)
        time.sleep(.18)
        _click(*point)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    wait("W", "N", "before")
    activate(CLOSE, DOOR)
    wait("W", "W", "initial-west")
    for _, _, direction, verb, point in TURNS:
        activate(verb, point)
        wait(direction, "N", f"turn-{direction}")
        activate(CLOSE, DOOR)
        wait(direction, direction, f"condition-{direction}", stable=.7 if direction == "N" else 0)
    return samples


def run(evidence):
    browser = json.loads((evidence / "browser-actor-facing.json").read_text())
    saved = evidence / "station-actor-facing.studio.json"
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
    (evidence / "native-actor-facing.json").write_text(json.dumps({
        "passed": True, "linked_sha256": linked, "ending_exit_codes": endings,
        "stages": check["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
