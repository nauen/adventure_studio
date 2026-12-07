"""Diagnostic only: is the shared actorFreeze flag a walk pause in stock v6?"""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _run
from adventure_studio.scumm_station_probe import ACTORS, PANELS, _measure, _measure_actor, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project


ACTOR = "SpeakerRobot"
MARK_AREA = (470, 244, 566, 298)
CLEAR, FROZEN = (48, 250, 240), (250, 48, 96)
WALK = f"walkActorTo({ACTOR}, 137, 135);"
WAIT = "delaySeconds(2);"


def make_case(compiler, root, freeze):
    with TemporaryDirectory() as work:
        story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    native = append_sequence_step(native, "Service", "StatusPanel", "Pull", "Actor Lauftempo",
                                  ACTOR, None, None, None, x=1, y=1)
    native = append_sequence_step(native, "Service", "StatusPanel", "Pull", "Actor laufen lassen",
                                  ACTOR, None, None, None, x=137, y=135)
    native = append_sequence_step(native, "Service", "StatusPanel", "Pull", "Warten",
                                  None, None, None, 2)
    patched = 0

    def compiler_runner(args, **kwargs):
        nonlocal patched
        source = Path(args[-1])
        if Path(args[0]).name == "scc" and source.name in ("Service.scc", "Service.compiler.scc"):
            text = source.read_text()
            assert text.count(WALK) == 1
            start = text.index(WALK) + len(WALK)
            end = text.index(WAIT, start) + len(WAIT)
            pause = f"setCurrentActor({ACTOR}); actorFreeze(); setCurrentActor(VAR_EGO);" if freeze else ""
            resume = f"setCurrentActor({ACTOR}); actorUnfreeze(); setCurrentActor(VAR_EGO);" if freeze else ""
            mark = (f"if (isActorMoving({ACTOR}) & 128) "
                    "setRoomColor(250,48,96,12); else setRoomColor(48,250,240,12);")
            text = text[:start] + "\n                " + pause + "\n                " + mark + text[start:end] + "\n" + resume + text[end:]
            source.write_text(text)
            (root / "fixture-Service.scc").write_text(text)
            patched += 1
        return subprocess.run(args, **kwargs)

    archive = export_native_project(native, compiler, root / "case.zip", runner=compiler_runner, story_raw=story)
    assert patched == 1
    game = root / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    return game


def observe(output, process, expected):
    def frame():
        assert process.poll() is None
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        rgb, area, _, _ = ACTORS["robot"]
        pixels, x = _measure_actor(image, area, rgb)
        return image, pixels, x, _measure(image, MARK_AREA, expected)[0]

    _, visible, start_x, _ = frame()
    assert visible >= 500 and abs(start_x - 288) <= 5
    _run(["xdotool", "mousemove", "414", "562", "sleep", ".15", "click", "1",
          "sleep", ".20", "mousemove", *map(str, PANELS["status"][2]),
          "sleep", ".15", "click", "1", "mousemove", "10", "10"], timeout=8)
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        image, pixels, x, mark = frame()
        if pixels >= 500 and mark >= 40:
            image.save(output / "flag-marker.png")
            first = x
            break
        time.sleep(.025)
    else:
        raise AssertionError("The live movement bit did not produce the expected Studio-room color")
    started = time.monotonic()
    samples = []
    while time.monotonic() - started < .9:
        image, pixels, x, mark = frame()
        assert pixels >= 500 and mark >= 40
        samples.append([round(time.monotonic() - started, 3), x])
        time.sleep(.045)
    image.save(output / "end-of-flag-window.png")
    assert len(samples) >= 5
    return {"start_x": start_x, "flag_x": first, "frames": samples, "distance": first - samples[-1][1]}


def run(compiler, output):
    results = {}
    for case, frozen in (("normal", False), ("freeze", True)):
        root = output / case
        root.mkdir(parents=True, exist_ok=True)
        game = make_case(compiler, root, frozen)
        result = play_station(game, root / "trace", game / "project.json", service_check_only=True,
                              service_observer=lambda folder, player: observe(folder, player, FROZEN if frozen else CLEAR))
        assert result["service_check_passed"]
        results[case] = result["service_observation"]
        (output / "native-freeze-observations.json").write_text(json.dumps(results, indent=2) + "\n")
    assert results["normal"]["distance"] >= 8 and results["freeze"]["distance"] >= 8, results
    (output / "native-v6-actor-freeze.json").write_text(json.dumps({
        "passed": True, "native_flag_set_but_walk_continues": True, "results": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
