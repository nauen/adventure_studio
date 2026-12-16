"""Observe a robot's motion and arrival message from the real Studio export."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

from PIL import ImageChops

from adventure_studio.scumm_dialogue_probe import _click as click, _run
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from check_v6_named_native_inspection import extract
from replay_station_authored_walk_targets import actor_walk_controls
from replay_station_room_notice import DEFAULT_TEXT


def observe(output, process):
    measure, _, await_positions = actor_walk_controls(output, process)

    # SDL clamps off-window motion to the game edge. Park inside the game,
    # below both the caption crop and actor measurements.
    def use(x, y):
        click(x, y)
        click(*PANELS["status"][2])
        _run(["xdotool", "mousemove", "206", "468"])

    def ink(image):
        diff = ImageChops.difference(baseline.crop(DEFAULT_TEXT), image.crop(DEFAULT_TEXT))
        return sum(diff.convert("L").histogram()[25:])

    _run(["xdotool", "mousemove", "206", "468"])
    initial = await_positions("start-at-origin", robot=288)
    baseline, _ = measure()
    use(232, 565)  # Close starts the patrol.
    until = time.monotonic() + 8
    while time.monotonic() < until:
        image, data = measure()
        _, x = data["robot"]
        if x is not None and 188 < x < 264:
            assert ink(image) < 40, "Arrival announced before the robot reached its destination"
            image.save(output / "mid-path.png")
            break
        time.sleep(.025)
    else:
        raise AssertionError(f"Native robot did not begin walking: {data}")
    use(230, 534)  # Open stops the cue and invokes its authored stop action.
    stopped_positions = []
    until = time.monotonic() + 3.5
    while time.monotonic() < until:
        image, data = measure()
        _, x = data["robot"]
        pixels = ink(image)
        if pixels >= 45:
            image.save(output / "unexpected-caption-after-stop.png")
            raise AssertionError(f"Stopped patrol changed {pixels} pixels in the caption area at X={x}")
        if x is not None:
            stopped_positions.append(x)
            if len(stopped_positions) > 10 and max(stopped_positions[-10:]) - min(stopped_positions[-10:]) > 1:
                stopped_positions = stopped_positions[-1:]
        time.sleep(.08)
    assert len(stopped_positions) >= 15 and max(stopped_positions) - min(stopped_positions) <= 1, stopped_positions
    stopped = stopped_positions[-1]
    assert 85 < stopped < 268, stopped
    image.save(output / "held-between-origin-and-destination.png")
    use(232, 565)
    until = time.monotonic() + 12
    while time.monotonic() < until:
        image, data = measure()
        _, x = data["robot"]
        pixels = ink(image)
        if pixels >= 75:
            assert x is not None and abs(x - 56) <= 5, (x, pixels)
            image.save(output / "arrival.png")
            return {"origin_x": initial["robot"], "stopped_x": stopped, "arrival_x": x,
                    "stable_sample_count": len(stopped_positions), "arrival_ink": pixels}
        time.sleep(.075)
    raise AssertionError("The restarted patrol did not reach its target and show the arrival notice")


def verify(output):
    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "game")
    witness = play_station(game, output / "patrol", game / "project.json",
                           service_check_only=True, service_observer=observe)
    assert witness["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-background-actor-movement.json").write_text(json.dumps({
        **witness["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.*")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
