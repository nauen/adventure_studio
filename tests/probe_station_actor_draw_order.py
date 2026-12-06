"""Isolated native source experiment for the draw-order opcode, not a Studio gate."""
from functools import partial
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio import scumm_toolchain
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click

VERBS = {"Open": (230, 534), "Pull": (399, 552), "Close": (232, 565)}
COLORS = ((230, 120, 45), (85, 195, 220))
WITNESS = (320, 365, 430, 465)
ROBOT = "SpeakerRobot"
REDRAW = (f"setActorElevation(getActorElevation({ROBOT}) + 1); "
          f"setActorElevation(getActorElevation({ROBOT}) - 1);")


def scene_source(original, source, room, *args, **kwargs):
    rendered = original(source, room, *args, **kwargs)
    if room != "Service":
        return rendered
    def layer(number, redraw=False):
        return f"setCurrentActor({ROBOT}); setActorLayer({number}); " + (REDRAW if redraw else "") + " setCurrentActor(VAR_EGO);"
    cases = {
        "Open": f"putActorAt(SpeakerTechnician, 80, 127, Service); putActorAt({ROBOT}, 90, 130, Service); " + layer(0, True),
        "Pull": layer(1),
        "Close": layer(1, True) + " delaySeconds(4); " + layer(0, True),
    }
    for value, (verb, script) in enumerate(cases.items(), 1):
        marker = f"case {verb}:\n            ASGameVar_LayerProbe = {value};"
        assert rendered.count(marker) == 1, (verb, "native test case missing")
        rendered = rendered.replace(marker, f"case {verb}:\n            {script}")
    return rendered


def observe(output, process):
    def command(verb):
        click(VERBS[verb])
        click(PANELS["status"][2])

    def witness():
        if process.poll() is not None:
            raise RuntimeError("ScummVM stopped before native actor ordering was visible")
        frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        area = frame.crop(WITNESS)
        counts = tuple(sum(close_rgb(pixel, color, 12) for pixel in area.getdata()) for color in COLORS)
        return frame, counts

    def wait(label, predicate, seconds=4):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            frame, counts = witness()
            if predicate(counts):
                frame.save(output / f"{label}.png")
                return counts
            time.sleep(.08)
        frame.save(output / f"{label}-not-observed.png")
        return None

    command("Open")
    baseline = wait("robot-in-front-by-ground-position", lambda counts: min(counts) > 40 and counts[1] > counts[0] + 45)
    assert baseline, "Both overlapping actors and the baseline robot foreground must be visible"
    flipped = lambda counts: counts[0] > baseline[0] + 45 and counts[1] < baseline[1] - 45
    command("Pull")
    direct = wait("technician-in-front-layer-only", flipped, 2.5)
    command("Close")
    redrawn = wait("technician-in-front-with-redraw", flipped)
    assert redrawn, "Explicit redraw must show the native draw-order swap"
    restored = wait("original-order-restored", lambda counts: counts == baseline, 7)
    assert restored, "Resetting the native zero layer must restore the original overlap"
    return {"layer_only_visible": direct is not None, "baseline_pixels": baseline,
            "changed_pixels": redrawn, "restored_pixels": restored}


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), output))
    for value, verb in enumerate(VERBS, 1):
        raw = append_sequence_step(raw, "Service", "StatusPanel", verb, "Spielvariable setzen",
                                   None, None, "var:LayerProbe", value)
    compiler = Path.home() / ".cache/adventure-studio/scummc-v6-walkbox-abi1"
    original = scumm_toolchain.inject_interaction_sequences
    with patch.object(scumm_toolchain, "inject_interaction_sequences", partial(scene_source, original)):
        archive = export_native_project(raw, compiler, output / "native-source-fixture.zip", story_raw=story)
    game = output / "game"
    with ZipFile(archive) as linked:
        linked.extractall(game)
    result = run(game, output / "native", game / "project.json", service_check_only=True, service_observer=observe)
    assert result["service_check_passed"]
    (output / "native-source-only-draw-order.json").write_text(json.dumps({
        "passed": True, **result["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
