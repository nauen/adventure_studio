"""Read real costume orientation and cue order in the exact Studio download."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click as click, _run
from adventure_studio.scumm_station_probe import ACTORS, ITEMS, PANELS, _measure, _measure_actor
from adventure_studio.scumm_station_probe import run as play_station
from station_actor_direction_artwork import DIRECTION_COLOR

LOOK = (335, 534)
MARK_REGION = (470, 244, 566, 298)
COSTUME_REGION = (740, 410, 791, 445)
START = (145, 41, 204)
FINISH = (34, 236, 114)
RESET = (115, 121, 131)


def observe(output, process, early=False):
    robot_color, roi, robot_origin, _ = ACTORS["robot"]

    def use(position):
        click(*LOOK)
        click(*position)
        _run(["xdotool", "mousemove", "813", "232"])

    def await_stage(label, direction, phase=RESET, tech=None):
        deadline = time.monotonic() + 16
        consecutive = 0
        while time.monotonic() < deadline:
            assert process.poll() is None
            im = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            pixels, x = _measure_actor(im, roi, robot_color)
            _, tx = _measure_actor(im, (192, 299, 832, 454), ACTORS["technician"][0])
            facing = {name: _measure(im, COSTUME_REGION, rgb)[0]
                      for name, rgb in DIRECTION_COLOR.items()}
            changed = _measure(im, MARK_REGION, phase)[0]
            good = (pixels >= 500 and x is not None and abs(x - robot_origin) <= 1
                    and facing[direction] >= 32 and all(v < 8 for k, v in facing.items() if k != direction)
                    and changed >= 40 and (tech is None or tx is not None and abs(tx - tech) <= 3))
            consecutive = consecutive + 1 if good else 0
            if consecutive >= 3:
                im.save(output / f"{label}.png")
                return {"facing": direction, "x": x, "target_x": tx, "pose_pixels": facing[direction],
                        "cue_pixels": changed}
            time.sleep(.07)
        im.save(output / f"{label}-not-observed.png")
        raise AssertionError(f"{label}: last native sample robot={x} tech={tx} facing={facing} cue={changed}")

    result = {"initial": await_stage("initial-west", "W", tech=32)}
    use(PANELS["alarm"][2])
    result["to_door"] = await_stage("object-door-east", "E", tech=32)
    use(PANELS["status"][2])
    result["before_turn"] = await_stage("before-actor-turn", "E", START, tech=32)
    if early:
        _run(["xdotool", "key", "Escape"])
    result["actor_on_left"] = await_stage("same-actor-target-west", "W", FINISH, tech=32)
    if not early:
        use(ITEMS["relay"][2])
        result["target_moved"] = await_stage("target-on-right", "W", RESET, tech=304)
        use(PANELS["status"][2])
        result["actor_on_right"] = await_stage("same-actor-target-east", "E", FINISH, tech=304)
    return result


def run(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-facing-targets.studio.json"
    proof = json.loads((browser / "browser-facing-targets.json").read_text())
    assert proof["passed"] and sha256(saved.read_bytes()).hexdigest() == proof["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == proof["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == proof["linked_sha256"]
    results = {}
    for mode in ("normal", "escape"):
        trial = play_station(game, output / mode, game / "project.json", service_check_only=True,
                             service_observer=lambda folder, player: observe(folder, player, mode == "escape"))
        assert trial["service_check_passed"]
        results[mode] = trial["service_observation"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-facing-targets.json").write_text(json.dumps({
        **proof, **results, "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
