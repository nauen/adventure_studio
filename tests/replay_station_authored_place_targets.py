"""Measure arrivals at a real named point and the absent-target guard."""
import json
from hashlib import sha256
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import _click as click, _run
from adventure_studio.scumm_station_probe import INVENTORY_REGION, ITEMS, PANELS, _measure, run as play_station
from replay_station_authored_walk_targets import actor_walk_controls


def observe(output, process, early=False):
    measure, _, position = actor_walk_controls(output, process)

    def use(point, verb=(335, 534)):
        click(*verb)
        # Native SCUMM reads the verb click before the world click.
        time.sleep(.18)
        click(*point)
        _run(["xdotool", "mousemove", "813", "232"])

    def await_moved_exit():
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            image, _ = measure()
            old = _measure(image, (224, 384, 255, 415), (57, 222, 90))[0]
            moved = _measure(image, (336, 392, 368, 424), (57, 222, 90))[0]
            if old < 10 and moved >= 500:
                image.save(output / "exit-visibly-moved.png")
                return
            time.sleep(.08)
        image.save(output / "exit-move-not-observed.png")
        raise AssertionError(f"Native move must be observed before placing again (old={old}, moved={moved})")

    result = {"original": position("original", tech=32, robot=288)}
    if not early:
        use(PANELS["alarm"][2])
        result["original_relay"] = position("placed-at-relay", tech=96, robot=288)
        use(ITEMS["relay"][2])
        result["original_exit"] = position("placed-at-original-exit", tech=16, robot=288)
        use((808, 396))
        await_moved_exit()
        use(ITEMS["relay"][2])
        result["moved_exit"] = position("placed-at-moved-exit", tech=72, robot=288)
        use(ITEMS["relay"][2], verb=(328, 506))
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            image, _ = measure()
            if _measure(image, INVENTORY_REGION, ITEMS["relay"][0])[0] > 30:
                image.save(output / "relay-held.png")
                break
            time.sleep(.08)
        else:
            image.save(output / "relay-not-held.png")
            raise AssertionError("The negative case needs an actual native inventory Relay")
        # Native actor binding is to the visible robot, not its retired hotspot.
        use((768, 420))
        position("otherwise-placed-before-guard", tech=40, robot=288)
        use(PANELS["alarm"][2])
        result["held_relay"] = position("held-relay-keeps-prior-position", tech=40, robot=288)
    use(PANELS["status"][2])
    position("before-door-arrival", tech=48, robot=288)
    if early:
        _run(["xdotool", "key", "Escape"])
    result["door"] = position("fixed-door-anchor", tech=296, robot=288)
    return result


def run(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-place-targets.studio.json"
    proof = json.loads((browser / "browser-place-targets.json").read_text())
    assert proof["passed"] and sha256(saved.read_bytes()).hexdigest() == proof["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == proof["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == proof["linked_sha256"]
    runs = {}
    for mode in ("normal", "escape"):
        trial = play_station(game, output / mode, game / "project.json", service_check_only=True,
                             service_observer=lambda folder, player: observe(folder, player, mode == "escape"))
        assert trial["service_check_passed"]
        runs[mode] = trial["service_observation"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-place-targets.json").write_text(json.dumps({
        **proof, **runs, "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
