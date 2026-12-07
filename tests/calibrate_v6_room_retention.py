"""Measure the unprotected room control before testing new memory actions."""
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import os
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _run, _walk_click
from adventure_studio.scumm_station_probe import PANELS, in_room, observation, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from replay_station_v6_room_preload import CLICK, physical_loads
from test_v6_room_preload import ROOM, TARGET, HOTSPOT, VERB, LABEL
from test_v6_room_retention_trace import (
    PRESSURE_ALLOCATION, PRESSURE_FINISHED, room_retention_events,
)
from test_v6_sound_retention_fixture import PRESSURE, retention_fixture


def calibration_project(studio_file, compiler, archive):
    with TemporaryDirectory() as work:
        studio, _ = retention_fixture(Path(work))
    story, native = parse_studio_project(studio)
    for label, target, amount in ((LABEL, TARGET, None), ("Warten", None, 7),
                                  ("Sound vorladen", PRESSURE[0], None), ("Warten", None, 7),
                                  ("Sound vorladen", PRESSURE[1], None)):
        native = append_sequence_step(native, ROOM, HOTSPOT, VERB, label, None, None, target, amount)
    export_native_project(native, compiler, archive, story_raw=story)
    studio_file.write_text(canonical_studio_project(story, native))


def witness(output, process, *, protected=False):
    trace = output / "scummvm.log"

    def log():
        return trace.read_text(errors="replace")

    def snapshot(label):
        if process.poll() is not None:
            raise RuntimeError("The stock game exited before the room-cache witness")
        ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(output / f"scummvm-{label}.png")
        return observation(output, label)

    before = snapshot("room-cache-before")
    assert in_room(before, "service")
    start = len(log())
    _run(["xdotool", "mousemove", "414", "562", "sleep", ".15", "click", "1",
          "sleep", ".20", "mousemove", *map(str, PANELS["status"][2]),
          "sleep", ".15", "click", "1", "sleep", ".15", "mousemove", "10", "10"], timeout=8)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        segment = log()[start:]
        waves = [m for m in PRESSURE_ALLOCATION.finditer(segment) if int(m[2]) >= 600_000]
        if len(waves) == 2 and PRESSURE_FINISHED in segment[waves[1].end():]:
            break
        if process.poll() is not None:
            raise RuntimeError("Stock runtime quit during the pressure waves")
        time.sleep(.15)
    else:
        raise AssertionError(f"Two authentic pressure waves did not finish: {segment[-2500:]}")
    stayed = snapshot("room-cache-after-pressure")
    assert in_room(stayed, "service") and before["room_pixel"] == stayed["room_pixel"]
    for actor, (before_count, before_x) in before["actors"].items():
        after_count, after_x = stayed["actors"][actor]
        assert min(before_count, after_count) >= 800 and before_x is not None and after_x is not None
        assert abs(before_x - after_x) <= 2, (actor, before_x, after_x)

    door = len(log())
    _walk_click(800, 400)
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        entered = snapshot("room-cache-entered")
        if in_room(entered, "reactor"):
            whole = log()
            action, travel = whole[start:door], whole[door:]
            assert CLICK in action and CLICK in travel
            action, travel = action[action.index(CLICK):], travel[travel.index(CLICK):]
            target, = set(physical_loads(travel))
            assert target not in physical_loads(whole[:start])
            return room_retention_events(action, travel, target, protected=protected) | {
                "target": target, "service_pixel": stayed["room_pixel"], "reactor_pixel": entered["room_pixel"]}
        time.sleep(.15)
    raise AssertionError("The original east door did not enter the Reactor")


def run(compiler, output):
    game = output / "game"
    game.mkdir(parents=True, exist_ok=True)
    archive = output / "control.zip"
    calibration_project(output / "pressure-control.studio.json", compiler, archive)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    replay = play_station(game, output / "trace", game / "project.json",
                          post_alarm_observer=partial(witness, protected=False), post_alarm_check_only=True)
    assert replay["post_alarm_check_passed"]
    (output / "room-retention-calibration.json").write_text(json.dumps({
        "passed": True, "control_no_protection": replay["post_alarm_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
