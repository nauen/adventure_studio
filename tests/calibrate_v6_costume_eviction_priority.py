"""Measure the stock release order of two costumes that are not being worn."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _run
from adventure_studio.scumm_project import COSTUME_PRELOAD_KIND
from adventure_studio.scumm_station_probe import PANELS, color_mask, in_room, observation, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from calibrate_v6_costume_preload import COSTUME, PREP_PANEL, ROBOT_REGION, ROOM, TECH_REGION, VERB
from replay_station_v6_costume_preload import LINKED
from replay_station_v6_room_preload import CLICK
from station_runtime_costume_oracle import BLUE, ORANGE
from test_v6_costume_retention_witness import costume_priority_events, costume_priority_fixture
from test_v6_room_retention_trace import PRESSURE_ALLOCATION, PRESSURE_FINISHED
from test_v6_sound_retention_fixture import PRESSURE


OTHER = "PracticeCape"


def control_project(folder):
    story, native = costume_priority_fixture(folder)
    for name in (COSTUME, OTHER):
        native = append_sequence_step(native, ROOM, PREP_PANEL, VERB, COSTUME_PRELOAD_KIND, None, None, name, None)
        native = append_sequence_step(native, ROOM, PREP_PANEL, VERB, "Warten", None, None, None, 7)
    native = append_sequence_step(native, ROOM, PREP_PANEL, VERB, "Sound vorladen", None, None, PRESSURE[0], None)
    return story, native


def observe(output, process, *, marked=False):
    trace = output / "scummvm.log"

    def snapshot(label):
        frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        frame.save(output / f"scummvm-{label}.png")
        assert in_room(observation(output, label), "service")
        assert color_mask(frame, TECH_REGION, ORANGE, 12).histogram()[255] >= 800
        assert color_mask(frame, ROBOT_REGION, BLUE, 12).histogram()[255] >= 800
        return frame

    before = snapshot("costume-priority-before")
    previous = trace.read_text(errors="replace")
    _run(["xdotool", "mousemove", "414", "562", "sleep", ".15", "click", "1",
          "sleep", ".20", "mousemove", *map(str, PANELS["alarm"][2]),
          "sleep", ".15", "click", "1", "sleep", ".15", "mousemove", "813", "232"], timeout=8)
    until = time.monotonic() + 30
    while time.monotonic() < until and process.poll() is None:
        segment = trace.read_text(errors="replace")[len(previous):]
        wave = next((m for m in PRESSURE_ALLOCATION.finditer(segment) if int(m[2]) >= 600_000), None)
        if wave and PRESSURE_FINISHED in segment[wave.end():]:
            after = snapshot("costume-priority-after")
            for region in (TECH_REGION, ROBOT_REGION):
                assert before.crop(region).tobytes() == after.crop(region).tobytes()
            assert CLICK in segment
            return costume_priority_events(previous, segment[segment.index(CLICK):], marked=marked) | {
                "pressure_id": int(wave[1]), "pressure_bytes": int(wave[2]),
            }
        time.sleep(.15)
    raise AssertionError("The live pressure wave did not finish")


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
    (output / "costume-priority-control.json").write_text(json.dumps({
        "passed": True, **replay["post_alarm_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
