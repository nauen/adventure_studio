"""Measure room-light changes at fixed pixels in the exact Chrome-linked game."""
import json
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, run as play_lighthouse
from adventure_studio.scumm_launch import close_rgb


PROBE = (552, 324)
CONTROL = (482, 358)
COLORS = ((200, 30, 250), (60, 17, 180), (60, 35, 90), (120, 70, 180))


def observe(output, process):
    def capture():
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    original = capture()
    baseline, control = original.getpixel(PROBE), original.getpixel(CONTROL)
    if not close_rgb(baseline, COLORS[-1], 6) or not close_rgb(control, (91, 65, 63), 7):
        raise AssertionError(f"Unexpected Workshop baseline: {baseline}, control {control}.")
    original.save(output / "workshop-light-original.png")

    def exercise(skip):
        label = "escape" if skip else "normal"
        rgb_targets = (COLORS[0], COLORS[-1]) if skip else COLORS
        _click(399, 552)
        time.sleep(0.25)
        _click(448, 400)  # real Pull on the existing Back2 object
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
        start = time.monotonic()
        frames = []
        matches = 0
        while len(frames) < len(rgb_targets) and time.monotonic() - start < 14:
            if process.poll() is not None:
                raise RuntimeError(f"ScummVM stopped during {label} lighting.")
            frame = capture()
            measured = frame.getpixel(PROBE)
            if frame.getpixel(CONTROL) != control:
                raise AssertionError("The untouched control pixel changed.")
            if close_rgb(measured, rgb_targets[len(frames)], 6):
                matches += 1
                if matches == 2:
                    frames.append((round(time.monotonic() - start, 3), measured))
                    matches = 0
                    frame.save(output / f"workshop-light-{label}-{len(frames)}.png")
                    if skip and len(frames) == 1:
                        subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
            else:
                matches = 0
            time.sleep(0.08)
        if len(frames) != len(rgb_targets):
            raise AssertionError(f"Missing visible phases for {label}: {frames}.")
        return frames

    normal = exercise(False)
    time.sleep(0.4)
    escaped = exercise(True)
    if normal[-1][0] - normal[0][0] < 4.8 or escaped[-1][0] - escaped[0][0] > 1.8:
        raise AssertionError("Escape did not reach the same final palette promptly.")
    return {"normal": normal, "escape": escaped, "control_rgb": control}


def run(evidence):
    browser = json.loads((evidence / "browser-room-light.json").read_text())
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    if not browser["passed"] or hashes != browser["linked_sha256"]:
        raise ValueError("The exact browser-linked game is required.")
    outcome = play_lighthouse(game, evidence / "gameplay", reward_rgb=(255, 220, 75),
                              bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                              workshop_observer=observe)
    endings = [outcome.get("uninterrupted_native_ending_exit_code"), outcome.get("loaded_native_ending_exit_code")]
    if not outcome["passed"] or endings != [0, 0]:
        raise AssertionError(f"The original endings did not both pass: {endings}.")
    (evidence / "native-room-light.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": endings,
        **outcome["workshop_action_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
