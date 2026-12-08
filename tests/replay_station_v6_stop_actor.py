"""Stop a character mid-walk, observe it holding, then start a new walk."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import _click as click, _run
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from replay_station_authored_walk_targets import actor_walk_controls


def observe(output, process):
    measure, _, await_positions = actor_walk_controls(output, process)

    def use(x, y):
        click(x, y)
        click(*PANELS["status"][2])
        _run(["xdotool", "mousemove", "813", "232"])

    initial = await_positions("start-at-origin", robot=288)
    use(232, 565)  # Close starts the regular authored walk.
    until = time.monotonic() + 10
    while time.monotonic() < until:
        image, data = measure()
        _, x = data["robot"]
        if x is not None and 188 < x < 264:
            image.save(output / "mid-path.png")
            break
        time.sleep(.025)
    else:
        raise AssertionError(f"Native robot did not begin walking: {data}")
    use(230, 534)  # Open stops the robot in place without moving him.
    verified = []
    until = time.monotonic() + 3.5
    while time.monotonic() < until:
        image, data = measure()
        _, x = data["robot"]
        if x is not None:
            verified.append(x)
            if len(verified) > 10 and max(verified[-10:]) - min(verified[-10:]) > 1:
                verified = verified[-1:]
        time.sleep(.08)
    assert len(verified) >= 15 and max(verified) - min(verified) <= 1, verified
    stopped = verified[-1]
    assert 85 < stopped < 268, stopped
    image.save(output / "held-between-origin-and-destination.png")
    use(232, 565)
    finished = await_positions("later-walk-reaches-destination", robot=56)
    return {"start_x": initial["robot"], "stopped_x": stopped, "later_x": finished["robot"],
            "stable_sample_count": len(verified)}


def play(browser, output):
    archive = browser / "studio.zip"
    proof = json.loads((browser / "browser-stop-actor.json").read_text())
    assert sha256(archive.read_bytes()).hexdigest() == proof["archive_sha256"]
    assert sha256((browser / "saved.studio.json").read_bytes()).hexdigest() == proof["project_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    for name, digest in proof["linked_sha256"].items():
        assert sha256((game / name).read_bytes()).hexdigest() == digest
    trial = play_station(game, output / "stop-actor", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert trial["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-stop-actor.json").write_text(json.dumps({
        **proof, "scummvm": trial["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
