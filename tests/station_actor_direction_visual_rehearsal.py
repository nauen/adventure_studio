"""Model-only rehearsal of imported direction art and the stock turn action."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import ACTORS, _click, _measure, _measure_actor, run
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from station_actor_direction_artwork import DIRECTION_COLOR, model_only_direction_costume

# These independent interactions leave the status/position/old alarm verbs untouched.
TURNS = (("Technician", "Open", "E", (232, 534), (586, 420)),
         ("Technician", "Pull", "N", (414, 562), (586, 420)),
         ("Robot", "Open", "W", (232, 534), (648, 420)))


def observe(output, process):
    robot_rgb, roi, origin, _ = ACTORS["robot"]
    observations = []
    def wait(direction, tag):
        until = time.monotonic() + 6
        while time.monotonic() < until:
            assert process.poll() is None
            im = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            pixels, x = _measure_actor(im, roi, robot_rgb)
            marks = {name: _measure(im, (740, 410, 791, 445), rgb)[0]
                     for name, rgb in DIRECTION_COLOR.items()}
            if pixels >= 500 and x is not None and abs(x-origin) <= 1 and marks[direction] >= 32 and all(
                    v < 8 for k,v in marks.items() if k != direction):
                im.save(output / f"native-facing-{tag}.png")
                observations.append((direction,x,marks))
                return
            time.sleep(.045)
        im.save(output / f"native-facing-{tag}-last.png")
        raise AssertionError(f"{direction}: actual {x} and marker pixels {marks}")
    wait("W", "initial")
    for _, _, direction, verb, point in TURNS:
        _click(*verb)
        time.sleep(.18)
        _click(*point)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)
        wait(direction, direction)
    return observations


def rehearse(source, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    raw = model_only_direction_costume(raw, output / "png-inputs")
    for hotspot, verb, direction, _, _ in TURNS:
        raw = append_sequence_step(raw, "Service", hotspot, verb, "Actor drehen", "SpeakerRobot",
                                   None, None, None, direction=direction)
    linked = export_native_project(raw, Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]),
                                   output / "model-fixture.zip", story_raw=story)
    game = output / "game"
    with ZipFile(linked) as bundle:
        for name in ("tentacle.000", "tentacle.001", "project.json", "game-goal.json"):
            bundle.extract(name, game)
    result = run(game, output / "observations", game / "project.json",
                 service_observer=observe, service_check_only=True)
    assert result["service_check_passed"]
    (output / "model-fixture-only.json").write_text(json.dumps({
        "model_fixture_only": True, "observations": result["service_observation"]
    }, indent=2) + "\n")


if __name__ == "__main__":
    rehearse(Path(sys.argv[1]), Path(sys.argv[2]))
