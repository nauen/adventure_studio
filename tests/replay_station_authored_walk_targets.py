"""Measure runtime-relative movement without changing the Studio download."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click as click
from adventure_studio.scumm_station_probe import ACTORS, ITEMS, PANELS, _measure_actor, run as play_station

LOOK_AT = (335, 534)
SERVICE_ACTOR_REGION = (192, 299, 832, 454)


def observe(output, process):
    def measure():
        assert process.poll() is None, "ScummVM stopped before observing the walks"
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        return image, {name: _measure_actor(image, SERVICE_ACTOR_REGION, details[0])
                       for name, details in ACTORS.items()}

    def use(position):
        click(*LOOK_AT)
        click(*position)

    def await_positions(label, *, tech=None, robot=None):
        stable = 0
        deadline = time.monotonic() + 16
        while time.monotonic() < deadline:
            image, result = measure()
            good = all(expected is None or (result[name][0] >= 100 and result[name][1] is not None
                       and abs(result[name][1] - expected) <= 6)
                       for name, expected in (("technician", tech), ("robot", robot)))
            stable = stable + 1 if good else 0
            if stable >= 5:
                image.save(output / f"{label}.png")
                return {name: value[1] for name, value in result.items()}
            time.sleep(.07)
        image.save(output / f"{label}-not-observed.png")
        raise AssertionError(f"{label}: last native actor samples {result}")

    initial = await_positions("original-actor-positions", tech=32, robot=288)
    use(PANELS["status"][2])
    near_right = await_positions("target-actor-on-the-right", tech=264, robot=288)
    use(ITEMS["relay"][2])
    await_positions("target-actor-moves-left", robot=64)
    use(PANELS["status"][2])
    near_left = await_positions("same-action-target-actor-now-left", tech=88, robot=64)
    use(PANELS["alarm"][2])
    near_door = await_positions("native-door-walk-point", tech=296, robot=64)
    return {"initial": initial, "relative_to_right": near_right, "relative_to_left": near_left,
            "native_door_walk_point": near_door}


def run(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-walk-targets.studio.json"
    proof = json.loads((browser / "browser-walk-targets.json").read_text())
    assert proof["passed"] and sha256(saved.read_bytes()).hexdigest() == proof["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == proof["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == proof["linked_sha256"]
    route = play_station(game, output / "walk-targets", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert route["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-walk-targets.json").write_text(json.dumps({
        **proof, **route["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")

if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
