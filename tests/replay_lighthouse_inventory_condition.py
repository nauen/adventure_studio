"""Replay the exact browser-linked Lighthouse game with the unmodified interpreter."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _run, run as play_lighthouse
from adventure_studio.scumm_launch import close_rgb
from lighthouse_inventory_condition_contract import COLORS, MARKER


def observe(output, process, stage):
    expected = COLORS[stage == "held"]
    point = (192 + 2 * MARKER[0], 184 + 2 * MARKER[1])
    control_point = (208, 224)
    before = ImageGrab.grab().convert("RGB")
    control = before.getpixel(control_point)
    if not close_rgb(control, (120, 70, 180), 6):
        raise AssertionError(f"{stage}: not in the Workshop before pulling: {control}")
    if close_rgb(before.getpixel(point), expected, 6):
        raise AssertionError(f"{stage} already shows the next reaction before clicking.")
    before.save(output / f"workshop-possession-{stage}-before.png")
    _click(416, 562)  # center of the visible Pull label, not its upper border
    time.sleep(.3)
    _run(["xdotool", "mousemove", "448", "400"])
    time.sleep(.2)
    ImageGrab.grab().save(output / f"workshop-possession-{stage}-verb.png")
    _click(448, 400)  # Back2; selecting Walk instead would leave the Workshop
    _run(["xdotool", "mousemove", "10", "10"])
    timeout = time.monotonic() + 10
    matches = 0
    while time.monotonic() < timeout:
        if process.poll() is not None:
            raise RuntimeError(f"ScummVM exited while checking {stage}: {process.returncode}")
        shot = ImageGrab.grab().convert("RGB")
        observed = shot.getpixel(point)
        if shot.getpixel(control_point) != control:
            shot.save(output / f"workshop-possession-{stage}-left-room.png")
            raise AssertionError(f"{stage}: Pull must stay in the Workshop.")
        matches = matches + 1 if close_rgb(observed, expected, 6) else 0
        if matches >= 2:
            shot.save(output / f"workshop-possession-{stage}.png")
            return {"before": before.getpixel(point), "observed": observed, "workshop_rgb": control}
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
