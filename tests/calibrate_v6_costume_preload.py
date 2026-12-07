"""Establish the first actual COST load at the normal authored wardrobe change."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from functools import partial
import json
import os
import re
import sys
import time

from PIL import Image, ImageDraw, ImageGrab

from adventure_studio.scumm_dialogue_probe import _run
from adventure_studio.scumm_project import ACTOR_COSTUME_CHANGE_KIND
from adventure_studio.scumm_station_probe import PANELS, color_mask, in_room, observation, run as play_station
from adventure_studio.studio_actors import create_costume
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_v6_room_preload import CLICK
from station_runtime_costume_oracle import BLUE, ORANGE


# The exact post-alarm route has already exchanged the characters' sides.
# The opening positions used by the earlier costume swap aren't valid here.
TECH_REGION = (690, 288, 750, 361)
ROBOT_REGION = (270, 390, 336, 467)


ROOM, VERB, ACTOR = "Service", "Pull", "SpeakerTechnician"
PREP_PANEL, CHANGE_PANEL = "AlarmPanel", "StatusPanel"
COSTUME = "MaintenanceCoat"
COAT_COLOR = (169, 72, 152)
COSTUME_LOAD = re.compile(r"(?m)^loadResource\(Costume,\s*(\d+)\)")


def costume_fixture(folder):
    story, native = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
    with Image.open(folder / "technician.png") as original:
        recolor = original.convert("RGBA")
    ImageDraw.Draw(recolor).rectangle((2, 10, 21, 25), fill=(*COAT_COLOR, 255))
    new_costume = folder / "maintenance-coat.png"
    recolor.save(new_costume)
    return story, create_costume(native, str(new_costume), COSTUME, playable=True)


def control_project(folder):
    story, native = costume_fixture(folder)
    native = append_sequence_step(native, ROOM, PREP_PANEL, VERB, "Warten", None, None, None, 1)
    native = append_sequence_step(native, ROOM, CHANGE_PANEL, VERB, ACTOR_COSTUME_CHANGE_KIND, ACTOR, None, COSTUME, None)
    return story, native


def observed_loads(previous, preparation, change, *, warm, target=None):
    if CLICK not in preparation or CLICK not in change:
        raise AssertionError("Two actual panel clicks are needed")
    prepared = [int(x) for x in COSTUME_LOAD.findall(preparation[preparation.index(CLICK):])]
    switched = [int(x) for x in COSTUME_LOAD.findall(change[change.index(CLICK):])]
    already = {int(x) for x in COSTUME_LOAD.findall(previous)}
    if target is None:
        candidates = [i for i in prepared + switched if i not in already]
        if len(candidates) != 1:
            raise AssertionError(f"Expected the only new costume load, got {candidates}")
        target, = candidates
    if target in already:
        raise AssertionError("The costume was already physically loaded before any author action")
    if ([x for x in prepared if x == target], [x for x in switched if x == target]) != (
        ([target], []) if warm else ([], [target])
    ):
        raise AssertionError(f"Costume {target} loaded in the wrong interval: {prepared=}, {switched=}")
    return {"target": target, "prepared": prepared, "changed": switched}


def observe(output, process, *, warm=False, target=None):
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
                return frame
            time.sleep(.15)
        if process.poll() is None:
            frame.save(output / f"scummvm-{label}-timeout.png")
        raise AssertionError(f"Expected costume at the technician's position: {label}")

    def pull(panel):
        _run(["xdotool", "mousemove", "414", "562", "sleep", ".15", "click", "1",
              "sleep", ".20", "mousemove", *map(str, PANELS[panel][2]),
              "sleep", ".15", "click", "1", "sleep", ".15", "mousemove", "813", "232"], timeout=8)

    before = snapshot("costume-resource-before", ORANGE)
    offset = len(log())
    pull("alarm")
    time.sleep(2)
    prepared = snapshot("costume-resource-prepared", ORANGE)
    between = len(log())
    pull("status")
    changed = snapshot("costume-resource-changed", COAT_COLOR)
    assert color_mask(changed, TECH_REGION, ORANGE, 12).histogram()[255] < 10
    for frame in (before, prepared, changed):
        assert color_mask(frame, ROBOT_REGION, BLUE, 12).histogram()[255] >= 800
        assert frame.crop(ROBOT_REGION).tobytes() == before.crop(ROBOT_REGION).tobytes()
    trace_text = log()
    return observed_loads(trace_text[:offset], trace_text[offset:between], trace_text[between:],
                          warm=warm, target=target)


def run(compiler, output):
    game = output / "game"
    game.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, native = control_project(Path(work))
    archive = output / "control.zip"
    (output / "control.studio.json").write_text(canonical_studio_project(story, native))
    export_native_project(native, compiler, archive, story_raw=story)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    replay = play_station(game, output / "trace", game / "project.json",
                          post_alarm_observer=partial(observe, warm=False), post_alarm_check_only=True)
    assert replay["post_alarm_check_passed"]
    (output / "costume-preload-control.json").write_text(json.dumps({
        "passed": True, **replay["post_alarm_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
