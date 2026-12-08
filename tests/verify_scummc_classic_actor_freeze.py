"""Diagnostic A/B: compiler spellings vs actual stock classic v6 motion."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops

from adventure_studio.scumm_dialogue_probe import _click as click, _run
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import append_selected_sequence_step, append_sequence_step
from replay_station_authored_walk_targets import actor_walk_controls
from test_native_object_script_running import source_fixture


REGION = (370, 275, 720, 324)
GUARD = "setCurrentActor(SpeakerRobot);\n                setActorStanding();"


def create(upstream, output, freeze):
    story, raw = source_fixture()
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", "Actor Lauftempo",
                               "SpeakerRobot", None, None, None, 2, 2)
    raw = append_selected_sequence_step(raw, "Service|StatusPanel|Close", "Actor laufen lassen",
                                        "SpeakerRobot", None, None, None, 56, 135)
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Open", "Figur anhalten",
                               "SpeakerRobot", None, None, None)
    raw = append_selected_sequence_step(raw, "Service|StatusPanel|Open", "Raummeldung anzeigen",
                                        None, None, None, None, 120, 54, subtitle="COMMAND WAS EXECUTED")
    patched = 0

    def runner(args, **kwargs):
        nonlocal patched
        source = Path(args[-1])
        if Path(args[0]).name == "scc" and source.name == "Service.scc":
            original = source.read_text()
            assert original.count(GUARD) == 1
            if freeze:
                modified = original.replace(GUARD, GUARD.replace("setActorStanding()", "actorFreeze()"))
                source.write_text(modified)
                patched += 1
            else:
                modified = original
            assert "COMMAND WAS EXECUTED" in modified
            (output / "Service.scc").write_text(modified)
        return subprocess.run(args, **kwargs)

    archive = export_native_project(raw, upstream, output / "game.zip", runner=runner, story_raw=story)
    assert patched == int(freeze)
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    return game


def observation(freeze, output, process):
    measure, _, await_positions = actor_walk_controls(output, process)

    def use(x, y):
        click(x, y)
        click(*PANELS["status"][2])
        _run(["xdotool", "mousemove", "813", "232"])

    await_positions("original", robot=288)
    use(232, 565)
    until = time.monotonic() + 10
    while time.monotonic() < until:
        before, data = measure()
        _, x = data["robot"]
        if x is not None and 188 < x < 264:
            before.save(output / "mid-path.png")
            break
        time.sleep(.025)
    else:
        raise AssertionError(f"Native robot did not begin walking: {data}")
    use(230, 534)
    seen = None
    samples = []
    until = time.monotonic() + 7
    while time.monotonic() < until:
        image, data = measure()
        _, x = data["robot"]
        diff = ImageChops.difference(before.crop(REGION), image.crop(REGION))
        notice = sum(diff.convert("L").histogram()[20:])
        if x is not None and x > 90 and notice >= 100 and seen is None:
            seen = (x, notice)
            image.save(output / "command-visible.png")
        if seen and x is not None:
            samples.append(x)
            if freeze and abs(x - 56) <= 6:
                image.save(output / "destination-after-freeze.png")
                break
        time.sleep(.06)
    assert seen and len(samples) >= 5, (seen, samples)
    if freeze:
        assert abs(samples[-1] - 56) <= 6 and seen[0] - samples[-1] > 45
    else:
        assert len(samples) >= 15 and 85 < samples[-1] < 268 and max(samples[-15:])-min(samples[-15:]) <= 1
        image.save(output / "still-at-stop.png")
    return {"first_confirmed_x": seen[0], "notice_pixels": seen[1], "final_x": samples[-1],
            "samples": len(samples)}


def run(upstream, output):
    from functools import partial
    output.mkdir()
    result = {}
    for mode in ("stop-control", "freeze"):
        target = output / mode
        target.mkdir()
        freeze = mode == "freeze"
        game = create(upstream, target, freeze)
        replay = play_station(game, target / "runtime", game / "project.json", service_check_only=True,
                              service_observer=partial(observation, freeze))
        assert replay["service_check_passed"]
        result[mode] = {"runtime": replay["service_observation"], "game_sha256": {
            name: sha256((game / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")}}
    assert result["stop-control"]["game_sha256"] != result["freeze"]["game_sha256"]
    (output / "classic-actor-freeze.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
