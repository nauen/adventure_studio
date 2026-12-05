"""Replay the exact browser-linked Lighthouse game with the unmodified interpreter."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _run, run as play_lighthouse
from adventure_studio.scumm_launch import close_rgb
from lighthouse_inventory_condition_contract import COLORS, MARKER


def _ink(image, region):
    crop = image.crop(region).convert("RGB")
    background = Image.new("RGB", crop.size, crop.getpixel((0, 0)))
    return ImageChops.difference(crop, background).convert("L").point(lambda x: 255 if x > 20 else 0)


def pull_selected(frame):
    """Match the visible sentence's first word to the actual Pull verb label."""
    label = _ink(frame, (390, 552, 443, 574))
    sentence = _ink(frame, (192, 472, 832, 497))
    if label.getbbox() is None or sentence.getbbox() is None:
        return False
    label = label.crop(label.getbbox())
    x, y, _, _ = sentence.getbbox()
    prefix = sentence.crop((x, y, x + label.width, y + label.height))
    return ImageChops.difference(label, prefix).getbbox() is None


def select_pull(output, stage):
    for _ in range(3):
        # Give ScummVM separate frames for the move, press, and release.
        _run(["xdotool", "mousemove", "416", "562", "sleep", "0.12",
              "mousedown", "1", "sleep", "0.15", "mouseup", "1"])
        time.sleep(.25)
        _run(["xdotool", "mousemove", "448", "400"])
        time.sleep(.25)
        shot = ImageGrab.grab()
        shot.save(output / f"workshop-possession-{stage}-verb.png")
        if pull_selected(shot):
            return
    raise AssertionError(f"{stage}: the on-screen sentence never selected Pull; Back2 was not clicked")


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
    select_pull(output, stage)
    _click(448, 400)  # Only after the UI confirms Pull, not the default Walk to.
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
