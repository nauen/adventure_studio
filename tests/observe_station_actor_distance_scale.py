"""Observe a native rule reacting to scale rather than world position."""
import time

from adventure_studio.scumm_dialogue_probe import _click as click, _run
from adventure_studio.scumm_station_probe import ACTORS, PANELS, _measure, actor_color_component
from replay_station_authored_proximity import CLOSE, FAR, LOOK, NEAR, REGION
from replay_station_authored_walk_targets import SERVICE_ACTOR_REGION, actor_walk_controls


def observe(output, process, *, distance=True):
    measure, _, _ = actor_walk_controls(output, process)

    def use(position, verb=CLOSE):
        click(*verb)
        time.sleep(.18)
        click(*position)
        _run(["xdotool", "mousemove", "813", "232"])

    def watch(label, color=None, original=None, reduced=False):
        stable = 0
        deadline = time.monotonic() + 14
        while time.monotonic() < deadline:
            image, result = measure()
            count, robot = actor_color_component(image, SERVICE_ACTOR_REGION, ACTORS["robot"][0], 18)
            tech_count, tech_x = result["technician"]
            pixels = 0 if color is None else _measure(image, REGION, color)[0]
            ratio = None if original is None else count / original["robot_pixels"]
            good = (tech_count >= 500 and tech_x is not None and abs(tech_x - 31.75) <= .6
                    and robot is not None and abs((robot[0] - 192) / 2 - 288) <= 2
                    and count >= 30 and (color is None or pixels >= 40)
                    and (ratio is None or (.08 <= ratio <= .65 if reduced else .88 <= ratio <= 1.12)))
            stable = stable + 1 if good else 0
            if stable >= 4:
                image.save(output / f"{label}.png")
                return {"tech_x": tech_x, "robot_x": (robot[0] - 192) / 2,
                        "robot_pixels": count, "size_ratio": ratio, "cue_pixels": pixels}
            time.sleep(.08)
        image.save(output / f"{label}-not-observed.png")
        raise AssertionError(f"{label}: ratio={ratio}, color count={pixels}, native actors={result}")

    use(PANELS["status"][2])
    initial = watch("size-255-distance-256" if distance else "size-255-rule", NEAR)
    # Choose fixed authored room hotspots rather than an actor sprite shrinking
    # underneath the pointer. Neither action may change native coordinates.
    use((808, 396), LOOK)
    watch("robot-shrinks-without-moving", original=initial, reduced=True)
    use(PANELS["status"][2])
    reduced = watch("size-127-distance-341" if distance else "size-127-rule", FAR, initial, True)
    use(PANELS["alarm"][2], LOOK)
    watch("robot-restores-without-moving", original=initial)
    use(PANELS["status"][2])
    restored = watch("size-255-distance-256-again" if distance else "size-255-rule-again", NEAR, initial)
    return {"original": initial, "reduced": reduced, "restored": restored}
