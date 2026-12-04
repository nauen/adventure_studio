"""Research proof only: read a real Actor's v6 room across native transfers."""

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from PIL import ImageGrab

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_station_probe import (
    HATCH_CLICK, WINDOW_CLICK, _click, actor_color_component, run as play_station,
    window_color_observation, window_indicators_visible,
)
from adventure_studio.scumm_toolchain import compile_story_game
from adventure_studio.studio_project import parse_studio_project
from station_actor_presence_source_fixture import ACTOR, ROOM, trial


SOURCE = "ec2a4fc58c0f6060767ab9d50bbe36940818000611a1db201fcbb8baf85b999c"
ROBOT_RGB = (85, 195, 220)
ROBOT_REGION = (584, 374, 685, 455)


def observe(output, process):
    def action(verb, target):
        # Select the actual stock Open/Close labels before clicking the object.
        _click(*{"o": (236, 534), "c": (240, 562)}[verb])
        time.sleep(.35)
        _click(*target)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def await_robot(present):
        end = time.monotonic() + 8
        while time.monotonic() < end:
            assert process.poll() is None
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            count, _ = actor_color_component(frame, ROBOT_REGION, ROBOT_RGB, 18)
            if (count >= 32 if present else count < 10):
                frame.save(output / f"native-actor-presence-transfer-{present}.png")
                return
            time.sleep(.125)
        frame.save(output / f"native-actor-presence-transfer-{present}-last.png")
        raise AssertionError(f"Native transfer did not change Robot visibility to {present}: {count}")

    def visit(label, present):
        end = time.monotonic() + 8
        phase = "active" if present else "idle"
        while time.monotonic() < end:
            assert process.poll() is None
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            colors, parts = window_color_observation(frame)
            count, center = actor_color_component(frame, ROBOT_REGION, ROBOT_RGB, 18)
            if window_indicators_visible(colors, phase, False, parts) and (
                    count >= 32 if present else count < 10):
                frame.save(output / f"native-actor-presence-{label}.png")
                return {"phase": label, "colors": colors, "robot_pixels": count, "robot_center": center}
            time.sleep(.125)
        frame.save(output / f"native-actor-presence-{label}-last.png")
        raise AssertionError(f"{label}: expected {phase} with actor present={present}; got {colors}, {count}")

    action("o", HATCH_CLICK)
    before = visit("before", False)
    action("o", WINDOW_CLICK)
    await_robot(True)
    action("o", HATCH_CLICK)
    during = visit("during", True)
    action("c", WINDOW_CLICK)
    await_robot(False)
    action("o", HATCH_CLICK)
    after = visit("after", False)
    return [before, during, after]


def run(upstream, evidence):
    saved = author_project(EXAMPLE.read_text(), evidence / "source")
    assert sha256(saved.encode()).hexdigest() == SOURCE
    _, source = parse_studio_project(saved)
    document = parse_document(source)
    build = evidence / "build"
    resources = build / "resources"
    resources.mkdir(parents=True)
    (build / "project.json").write_text(source)
    export_document(document, resources)
    room_source = resources / (ROOM + ".scc")
    amended = trial(room_source.read_text())
    room_source.write_text(amended)
    (evidence / "source" / "Airlock-actor-trial.scc").write_text(amended)
    compiler = evidence / "scummc"
    shutil.copytree(upstream, compiler)
    game = compile_story_game(build, compiler, evidence / "game")
    shutil.rmtree(compiler)
    outcome = play_station(game, evidence / "gameplay", build / "project.json", airlock_pacing_observer=observe)
    codes = [outcome.get("normal_native_ending_exit_code"), outcome.get("loaded_native_ending_exit_code")]
    assert outcome["passed"] and codes == [0, 0]
    (evidence / "stock-actor-presence-source.json").write_text(json.dumps({
        "passed": True, "actor": ACTOR, "scope": "Source-only, not a Studio authoring path",
        "observations": outcome["airlock_pacing_observation"], "ending_exit_codes": codes,
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
