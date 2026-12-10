"""Measure native DOTT dispatch without changing or recompiling the linked game."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import PANELS, run as play_station


INPUT = re.compile(r"Area=(\d+) cmd=(\d+) button=(\d+)")


def observe(output, process):
    log = output / "scummvm.log"

    def hits():
        return [tuple(map(int, row)) for row in INPUT.findall(log.read_text(errors="replace"))]

    def click_at(point, button):
        assert process.poll() is None
        before = len(hits())
        subprocess.run(["xdotool", "mousemove", *map(str, point)], check=True, timeout=5)
        time.sleep(.15)
        subprocess.run(["xdotool", "click", str(button)], check=True, timeout=5)
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            emitted = hits()[before:]
            if emitted:
                assert len(emitted) == 1
                return emitted[0]
            time.sleep(.045)
        raise AssertionError(f"Native input handler did not log {point} button {button}")

    scene = PANELS["status"][2]
    toolbar = (232, 565)
    rows = {
        "scene_right": click_at(scene, 3),
        "scene_left": click_at(scene, 1),
        "toolbar_right": click_at(toolbar, 3),
    }
    assert rows["scene_right"] == (2, 0, 2), rows
    assert rows["scene_left"] == (2, 0, 1), rows
    assert rows["toolbar_right"][0] != 2 and rows["toolbar_right"][1] and rows["toolbar_right"][2] == 2, rows
    return rows


def run(bundle, output):
    output.mkdir(parents=True, exist_ok=True)
    expect = "72f04aebc8ea9d808276fce5c3aa86b3e774e48e2852e7e4aa8ad51bf1d882fc"
    assert sha256(bundle.read_bytes()).hexdigest() == expect
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(bundle) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    result = play_station(game, output / "stock", game / "project.json",
                          service_check_only=True, service_observer=observe, engine_debug=True)
    assert result["service_check_passed"]
    (output / "native-input-dispatch.json").write_text(json.dumps({
        "linked_fixture_sha256": expect,
        "uses_unchanged_DOTT_input_handler": True,
        "adds_a_Studio_input_profile": False,
        "events": result["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
