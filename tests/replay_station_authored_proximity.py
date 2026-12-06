"""Read the actual native threshold, then a held target that must not match."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import _click as click, _run
from adventure_studio.scumm_station_probe import INVENTORY_REGION, ITEMS, PANELS, _measure, run as play_station
from replay_station_authored_walk_targets import actor_walk_controls

LOOK, CLOSE, PICK = (335, 534), (240, 562), (328, 506)
REGION = (470, 244, 566, 298)
NEAR, FAR, RESET = (250, 48, 96), (48, 250, 240), (115, 121, 131)


def observe(output, process):
    measure, _, _ = actor_walk_controls(output, process)

    def use(point, verb=CLOSE):
        click(*verb)
        time.sleep(.18)
        click(*point)
        _run(["xdotool", "mousemove", "813", "232"])

    def await_stage(label, color, as_x, held=False):
        stable = 0
        deadline = time.monotonic() + 14
        while time.monotonic() < deadline:
            image, result = measure()
            count, x = result["technician"]
            pixels = _measure(image, REGION, color)[0]
            inventory = _measure(image, INVENTORY_REGION, ITEMS["relay"][0])[0]
            good = (count >= 500 and x is not None and abs(x - (as_x - .25)) <= .45
                    and pixels >= 40 and (inventory >= 30 if held else inventory < 10))
            stable = stable + 1 if good else 0
            if stable >= (8 if held else 3):
                image.save(output / f"{label}.png")
                return {"tech_x": x, "cue_pixels": pixels, "relay_inventory_pixels": inventory}
            time.sleep(.08)
        image.save(output / f"{label}-not-observed.png")
        raise AssertionError(f"{label}: last native sample x={x} cue={pixels} held={inventory}")

    use(PANELS["status"][2])
    boundary = await_stage("distance-64-matches-at-most", NEAR, 32)
    use((808, 396), LOOK)
    await_stage("moved-one-pixel-farther", RESET, 31)
    use(PANELS["status"][2])
    farther = await_stage("distance-65-is-far", FAR, 31)
    use((768, 420), LOOK)
    await_stage("moved-one-pixel-closer", FAR, 33)
    use(PANELS["status"][2])
    nearer = await_stage("distance-63-is-near", NEAR, 33)
    use((808, 396), LOOK)
    await_stage("reset-before-pickup", RESET, 31)
    use(ITEMS["relay"][2], PICK)
    await_stage("relay-is-held", RESET, 31, held=True)
    use(PANELS["status"][2])
    held = await_stage("held-target-does-not-match-either-variant", RESET, 31, held=True)
    return {"boundary": boundary, "farther": farther, "nearer": nearer, "held": held}


def run(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-proximity.studio.json"
    proof = json.loads((browser / "browser-proximity.json").read_text())
    assert proof["passed"] and sha256(saved.read_bytes()).hexdigest() == proof["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == proof["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == proof["linked_sha256"]
    trial = play_station(game, output / "proximity", game / "project.json", service_check_only=True,
                         service_observer=observe)
    assert trial["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-proximity.json").write_text(json.dumps({
        **proof, **trial["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
