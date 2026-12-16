"""Measure the unprotected, unworn costume before enabling a lock action."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _run
from adventure_studio.scumm_project import ACTOR_COSTUME_CHANGE_KIND, COSTUME_PRELOAD_KIND
from adventure_studio.scumm_station_probe import PANELS, color_mask, in_room, observation, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from calibrate_v6_costume_preload import (
    ACTOR, CHANGE_PANEL, COAT_COLOR, COSTUME, COSTUME_LOAD, PREP_PANEL, ROBOT_REGION, ROOM, TECH_REGION, VERB,
)
from replay_station_v6_costume_preload import LINKED
from replay_station_v6_room_preload import CLICK
from station_runtime_costume_oracle import BLUE, ORANGE
from test_v6_costume_retention_witness import costume_pressure_fixture, costume_retention_events
from test_v6_room_retention_trace import PRESSURE_ALLOCATION, PRESSURE_FINISHED
from test_v6_sound_retention_fixture import PRESSURE


def control_project(folder):
    story, native = costume_pressure_fixture(folder)
    for label, target, amount in ((COSTUME_PRELOAD_KIND, COSTUME, None), ("Warten", None, 7),
                                  ("Sound vorladen", PRESSURE[0], None), ("Warten", None, 7),
                                  ("Sound vorladen", PRESSURE[1], None)):
        native = append_sequence_step(native, ROOM, PREP_PANEL, VERB, label, None, None, target, amount)
    native = append_sequence_step(native, ROOM, CHANGE_PANEL, VERB, ACTOR_COSTUME_CHANGE_KIND,
                                  ACTOR, None, COSTUME, None)
    return story, native


def observe(output, process, *, protected=False):
    trace = output / "scummvm.log"

    def log():
        return trace.read_text(errors="replace")

    def snapshot(label, color):
        until = time.monotonic() + 8
        while time.monotonic() < until and process.poll() is None:
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if color_mask(frame, TECH_REGION, color, 12).histogram()[255] >= 800:
                frame.save(output / f"scummvm-{label}.png")
                assert in_room(observation(output, label), "service")
                assert color_mask(frame, ROBOT_REGION, BLUE, 12).histogram()[255] >= 800
                return frame
            time.sleep(.15)
        if process.poll() is None:
            frame.save(output / f"scummvm-{label}-timeout.png")
        raise AssertionError(f"Expected costume at the technician's position: {label}")

    def pull(panel):
        _run(["xdotool", "mousemove", "414", "562", "sleep", ".15", "click", "1",
              "sleep", ".20", "mousemove", *map(str, PANELS[panel][2]),
              "sleep", ".15", "click", "1", "sleep", ".15", "mousemove", "813", "232"], timeout=8)

    before = snapshot("costume-retention-before", ORANGE)
    begin = len(log())
    pull("alarm")
    until = time.monotonic() + 30
    while time.monotonic() < until and process.poll() is None:
        segment = log()[begin:]
        waves = [m for m in PRESSURE_ALLOCATION.finditer(segment) if int(m[2]) >= 600_000]
        if len(waves) == 2 and PRESSURE_FINISHED in segment[waves[1].end():]:
            break
        time.sleep(.15)
    else:
        raise AssertionError("Two real pressure waves never finished")
    held = snapshot("costume-retention-after-pressure", ORANGE)
    assert before.crop(TECH_REGION).tobytes() == held.crop(TECH_REGION).tobytes()
    wardrobe = len(log())
    pull("status")
    changed = snapshot("costume-retention-changed", COAT_COLOR)
    assert color_mask(changed, TECH_REGION, ORANGE, 12).histogram()[255] < 10
    for frame in (held, changed):
        assert frame.crop(ROBOT_REGION).tobytes() == before.crop(ROBOT_REGION).tobytes()
    whole = log()
    action, change = whole[begin:wardrobe], whole[wardrobe:]
    assert CLICK in action and CLICK in change
    action, change = action[action.index(CLICK):], change[change.index(CLICK):]
    target, = set(map(int, COSTUME_LOAD.findall(change))) - set(map(int, COSTUME_LOAD.findall(whole[:begin])))
    return costume_retention_events(whole[:begin], action, change, target, protected=protected) | {
        "target": target, "pressure_ids": [int(m[1]) for m in waves], "pressure_bytes": [int(m[2]) for m in waves],
    }


def run(compiler, output):
    game = output / "game"
    game.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, native = control_project(Path(work))
    archive = output / "control.zip"
    (output / "control.studio.json").write_text(canonical_studio_project(story, native))
    export_native_project(native, compiler, archive, story_raw=story)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    replay = play_station(game, output / "trace", game / "project.json",
                          post_alarm_observer=observe, post_alarm_check_only=True)
    assert replay["post_alarm_check_passed"]
    (output / "costume-retention-control.json").write_text(json.dumps({
        "passed": True, **replay["post_alarm_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
