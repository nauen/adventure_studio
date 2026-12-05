"""Measure live motion and the selected Studio branch in the exact Chrome export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import ACTORS, PANELS, _click, _measure, _measure_actor, run as play_station
from station_actor_motion_condition_oracle import verify_motion_condition


OPEN = (230, 534)
PUSH = (392, 524)
REGION = (470, 244, 566, 298)  # Station's existing background palette index 12.
STANDING_MARK = (48, 250, 240)
MOVING_MARK = (250, 48, 96)


def observe(output, process):
    robot_rgb, robot_area, origin, destination = ACTORS["robot"]
    alarm_rgb, alarm_area, alarm = PANELS["alarm"]
    panel = PANELS["status"][2]
    frames = []

    def shot():
        assert process.poll() is None, "Stock ScummVM ended during the movement probe"
        im = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        pixels, x = _measure_actor(im, robot_area, robot_rgb)
        standing = _measure(im, REGION, STANDING_MARK)[0]
        moving = _measure(im, REGION, MOVING_MARK)[0]
        alarm_pixels = _measure(im, alarm_area, alarm_rgb)[0]
        result = (x, standing, moving, pixels, alarm_pixels)
        frames.append(result)
        return im, result

    def wait(label, accepts, seconds=7):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            image, result = shot()
            if accepts(*result):
                image.save(output / f"native-motion-{label}.png")
                return result[:3]
            time.sleep(.025)
        image.save(output / f"native-motion-{label}-last.png")
        raise AssertionError(f"{label}: no expected native frame; last observation {result}")

    def activate(verb, point, pause=.12):
        _click(*verb)
        time.sleep(pause)
        _click(*point)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def near(x, target, pixels):
        return x is not None and abs(x - target) <= 5 and pixels >= 500

    try:
        wait("untriggered", lambda x, s, m, n, a: near(x, origin, n) and s < 10 and m < 10)
        activate(OPEN, panel)
        waiting = wait("standing", lambda x, s, m, n, a: near(x, origin, n) and s >= 40 and m < 10)
        activate(PUSH, alarm)
        wait("motion-start", lambda x, s, m, n, a:
             a > 500 and x is not None and destination + 8 < x < origin - 4 and n >= 500,
             seconds=2)
        activate(OPEN, panel)
        moving = wait("moving", lambda x, s, m, n, a:
                      x is not None and destination + 8 < x < origin - 8 and n >= 500 and m >= 40 and s < 10,
                      seconds=2)
        wait("arrived-before-open", lambda x, s, m, n, a: near(x, destination, n) and m >= 40 and s < 10)
        activate(OPEN, panel)
        arrived = wait("standing-again", lambda x, s, m, n, a: near(x, destination, n) and s >= 40 and m < 10)
        stages = (waiting, moving, arrived)
        verify_motion_condition(stages)
        return stages
    finally:
        (output / "native-motion-frames.json").write_text(json.dumps(frames, indent=2) + "\n")


def run(evidence):
    browser = json.loads((evidence / "browser-actor-movement.json").read_text())
    saved = evidence / "station-actor-movement.studio.json"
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
    (evidence / "native-actor-movement.json").write_text(json.dumps({
        "passed": True, "linked_sha256": linked, "ending_exit_codes": endings,
        "stages": check["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
