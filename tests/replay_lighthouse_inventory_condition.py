"""Replay the exact browser-linked Lighthouse game with the unmodified interpreter."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _run, run as play_lighthouse
from lighthouse_inventory_condition_contract import COLORS, MARKER


def observe(output, process, stage):
    expected = COLORS[stage == "held"]
    point = (192 + 2 * MARKER[0], 184 + 2 * MARKER[1])
    before = ImageGrab.grab().convert("RGB")
    if before.getpixel(point) == expected:
        raise AssertionError(f"{stage} already shows the next reaction before clicking.")
    _click(399, 552)  # real Pull on Back2, not navigation
    time.sleep(.25)
    _click(448, 400)
    _run(["xdotool", "mousemove", "10", "10"])
    timeout = time.monotonic() + 10
    while time.monotonic() < timeout:
        if process.poll() is not None:
            raise RuntimeError(f"ScummVM exited while checking {stage}: {process.returncode}")
        shot = ImageGrab.grab().convert("RGB")
        observed = shot.getpixel(point)
        if observed == expected:
            shot.save(output / f"workshop-possession-{stage}.png")
            return {"before": before.getpixel(point), "observed": observed}
        time.sleep(.1)
    shot.save(output / f"workshop-possession-{stage}-last.png")
    raise AssertionError(f"{stage}: expected {expected}, observed {observed}")


def run(evidence):
    browser = json.loads((evidence / "browser-inventory-condition.json").read_text())
    saved = evidence / "lighthouse-inventory-condition.studio.json"
    assert browser["passed"] and sha256(saved.read_bytes()).hexdigest() == browser["saved_sha256"]
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in (*names, "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    assert hashes == browser["linked_sha256"]
    native = play_lighthouse(game, evidence / "native", reward_rgb=(255, 220, 75),
                             bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                             workshop_inventory_observer=observe)
    codes = [native.get("uninterrupted_native_ending_exit_code"),
             native.get("loaded_native_ending_exit_code")]
    assert native["passed"] and codes == [0, 0]
    (evidence / "native-inventory-condition.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": codes,
        "workshop_reactions": native["workshop_inventory_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
