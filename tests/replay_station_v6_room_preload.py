"""From the alarm through the existing east door in stock ScummVM."""
from hashlib import sha256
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
    evidence = None if cold_only else json.loads((exports / "browser-v6-room-preload.json").read_text())
    for case in (("cold",) if cold_only else ("cold", "prepared")):
        game = output / case / "game"
        game.mkdir(parents=True, exist_ok=True)
        archive_path = exports / f"{case}.zip"
        if evidence is not None:
            claim = evidence[case]
            assert sha256(archive_path.read_bytes()).hexdigest() == claim["archive_sha256"]
            assert sha256((exports / f"{case}.studio.json").read_bytes()).hexdigest() == claim["project_sha256"]
        with ZipFile(archive_path) as archive:
            for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
                (game / name).write_bytes(archive.read(name))
            if evidence is not None:
                assert {name: sha256((game / name).read_bytes()).hexdigest()
                        for name in ("project.json", "tentacle.000", "tentacle.001")} == claim["linked_sha256"]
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
        game = output / "prepared" / "game"
        regression = play_station(game, output / "both-endings", game / "project.json")
        assert regression["passed"] and regression["native_both_endings_same_visible_consequence"]
        assert regression["native_checkpoint_unchanged"]
    (output / "native-room-preload.json").write_text(json.dumps({
        "passed": True, "cold_only": cold_only, "reactor_id": reactor_id, "cases": results,
        "both_endings_passed": not cold_only,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]), cold_only="--cold-only" in sys.argv[3:])
