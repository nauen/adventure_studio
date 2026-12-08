"""Read the actual native threshold, then a held target that must not match."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import _click as click, _run
from adventure_studio.scumm_station_probe import INVENTORY_REGION, ITEMS, PANELS, _measure, run as play_station
from replay_station_authored_walk_targets import SERVICE_ACTOR_REGION, actor_walk_controls
from adventure_studio.scumm_station_probe import ACTORS, actor_color_component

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



def observe_point(output, process):
    measure, _, _ = actor_walk_controls(output, process)

    def use(point, verb=CLOSE):
        click(*verb)
        time.sleep(.18)
        click(*point)
        _run(["xdotool", "mousemove", "813", "232"])

    def await_stage(label, color, expected_y=None):
        stable = 0
        deadline = time.monotonic() + 14
        while time.monotonic() < deadline:
            image, result = measure()
            count, x = result["technician"]
            _, xy = actor_color_component(image, SERVICE_ACTOR_REGION, ACTORS["technician"][0], 18)
            pixels = _measure(image, REGION, color)[0]
            y = None if xy is None else xy[1]
            good = (count >= 500 and x is not None and abs(x - 31.75) <= .45 and y is not None
                    and (expected_y is None or abs(y - expected_y) <= 2) and pixels >= 40)
            stable = stable + 1 if good else 0
            if stable >= 4:
                image.save(output / f"{label}.png")
                return {"tech_x": x, "sprite_screen_y": y, "cue_pixels": pixels}
            time.sleep(.08)
        image.save(output / f"{label}-not-observed.png")
        raise AssertionError(f"{label}: last native sample x={x} y={y} cue={pixels}")

    use(PANELS["status"][2])
    boundary = await_stage("point-48-at-most", NEAR)
    y = boundary["sprite_screen_y"]
    use((808, 396), LOOK)
    await_stage("point-moved-only-on-y", RESET, y - 8)
    use(PANELS["status"][2])
    farther = await_stage("point-49-is-far", FAR, y - 8)
    use((768, 420), LOOK)
    await_stage("point-back-to-original-y", FAR, y)
    use(PANELS["status"][2])
    restored = await_stage("point-48-after-return", NEAR, y)
    return {"boundary": boundary, "farther": farther, "restored": restored}


def observe_room_object(output, process):
    measure, _, _ = actor_walk_controls(output, process)

    def use(point, verb=CLOSE):
        click(*verb)
        time.sleep(.18)
        click(*point)
        _run(["xdotool", "mousemove", "813", "232"])

    def await_stage(label, color, expected_x):
        stable = 0
        deadline = time.monotonic() + 14
        while time.monotonic() < deadline:
            image, result = measure()
            # The puzzle runs before the alarm is armed, while its panel is green.
            # Exclude the adjacent StatusPanel, which uses the same idle color.
            idle = (57, 222, 90)
            original_region, moved_region = PANELS["alarm"][1], (352, 264, 384, 296)
            here, other = ((original_region, moved_region) if expected_x == 48
                           else (moved_region, original_region))
            count, x = _measure(image, here, idle)
            other_count, _ = _measure(image, other, idle)
            pixels = _measure(image, REGION, color)[0]
            good = (count >= 250 and other_count < 40 and x is not None
                    and abs(x - expected_x) <= 3 and pixels >= 40)
            stable = stable + 1 if good else 0
            if stable >= 4:
                image.save(output / f"{label}.png")
                return {"object_center_x": x, "object_pixels": count,
                        "other_location_pixels": other_count, "cue_pixels": pixels}
            time.sleep(.08)
        image.save(output / f"{label}-not-observed.png")
        raise AssertionError(f"{label}: last native sample object x={x} pixels={count} elsewhere={other_count} marker={pixels}")

    use(PANELS["status"][2])
    original = await_stage("object-original-far", FAR, 48)
    use((808, 396), LOOK)
    await_stage("object-moved-before-testing", RESET, 88)
    use(PANELS["status"][2])
    moved = await_stage("object-moved-near", NEAR, 88)
    use((768, 420), LOOK)
    await_stage("object-returned-before-testing", NEAR, 48)
    use(PANELS["status"][2])
    restored = await_stage("object-restored-far", FAR, 48)
    return {"original": original, "moved": moved, "restored": restored}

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
    observer = observe_point if proof.get("point") else observe
    if proof.get("room_object"):
        observer = observe_room_object
    if proof.get("scale") or proof.get("current_scale"):
        from functools import partial
        from observe_station_actor_distance_scale import observe as observe_scale
        observer = partial(observe_scale, distance=not proof.get("current_scale"))
    trial = play_station(game, output / "proximity", game / "project.json", service_check_only=True,
                         service_observer=observer)
    assert trial["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-proximity.json").write_text(json.dumps({
        **proof, **trial["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
