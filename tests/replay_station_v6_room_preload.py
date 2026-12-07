"""From the alarm through the existing east door in stock ScummVM."""
import json
import os
from pathlib import Path
import re
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _run, _walk_click
from adventure_studio.scumm_station_probe import PANELS, in_room, observation, run as play_station

ROOM_LOAD = re.compile(r"(?m)^loadResource\(Room,\s*(\d+)\)")
CLICK = "DEBUG: Area=2 cmd=0 button=1"


def physical_loads(log):
    return [int(index) for index in ROOM_LOAD.findall(log)]


def observe(output, process):
    trace = output / "scummvm.log"

    def log():
        return trace.read_text(errors="replace")

    def capture(label):
        if process.poll() is not None:
            raise RuntimeError("The stock game exited before the room witness")
        ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(output / f"scummvm-{label}.png")
        return observation(output, label)

    before = capture("room-preload-before")
    assert in_room(before, "service")
    start = len(log())
    _run(["xdotool", "mousemove", "414", "562", "sleep", ".15", "click", "1",
          "sleep", ".20", "mousemove", *map(str, PANELS["status"][2]),
          "sleep", ".15", "click", "1", "sleep", ".15", "mousemove", "10", "10"], timeout=8)
    time.sleep(2)
    prepared = capture("room-preload-prepared")
    assert in_room(prepared, "service") and before["room_pixel"] == prepared["room_pixel"]
    for actor, (before_count, before_x) in before["actors"].items():
        after_count, after_x = prepared["actors"][actor]
        assert min(before_count, after_count) >= 800 and before_x is not None and after_x is not None
        assert abs(before_x - after_x) <= 2, (actor, before_x, after_x)
    at_door = len(log())
    _walk_click(800, 400)
    end = time.monotonic() + 15
    while time.monotonic() < end:
        entered = capture("room-preload-entered")
        if in_room(entered, "reactor"):
            whole = log()
            prep_segment, door_segment = whole[start:at_door], whole[at_door:]
            assert CLICK in prep_segment and CLICK in door_segment
            return {"before": physical_loads(whole[:start]),
                    "prepared": physical_loads(prep_segment[prep_segment.index(CLICK):]),
                    "entered": physical_loads(door_segment[door_segment.index(CLICK):]),
                    "prepared_pixel": prepared["room_pixel"], "entered_pixel": entered["room_pixel"]}
        time.sleep(.15)
    raise AssertionError("The first real passage did not reach the Reactor")


def run(exports, output, cold_only=False):
    results = {}
    for case in (("cold",) if cold_only else ("cold", "prepared")):
        game = output / case / "game"
        game.mkdir(parents=True, exist_ok=True)
        with ZipFile(exports / f"{case}.zip") as archive:
            for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
                (game / name).write_bytes(archive.read(name))
        result = play_station(game, output / case / "trace", game / "project.json",
                              post_alarm_observer=observe, post_alarm_check_only=True)
        assert result["post_alarm_check_passed"]
        results[case] = result["post_alarm_observation"]
    cold = results["cold"]
    reactor_id, = set(cold["entered"])
    assert reactor_id not in cold["before"] and reactor_id not in cold["prepared"], cold
    if not cold_only:
        prepared = results["prepared"]
        assert reactor_id not in prepared["before"] and reactor_id not in prepared["entered"], prepared
        assert prepared["prepared"].count(reactor_id) == 1, prepared
        assert [prepared["prepared_pixel"], prepared["entered_pixel"]] == [
            cold["prepared_pixel"], cold["entered_pixel"],
        ]
    (output / "native-room-preload.json").write_text(json.dumps({
        "passed": True, "cold_only": cold_only, "reactor_id": reactor_id, "cases": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]), cold_only="--cold-only" in sys.argv[3:])
