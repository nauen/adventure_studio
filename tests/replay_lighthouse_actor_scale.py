"""Measure the authored Actor silhouette in the exact Chrome-exported Lighthouse game."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import Image, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, run as play_lighthouse


REGION = (482, 354, 580, 454)
RED = (197, 40, 41)
CONTROL = ((490, 324), (560, 352), (540, 450))


def observe(output, process, door):
    def capture():
        if process.poll() is not None:
            raise RuntimeError("ScummVM exited during the scale replay.")
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def silhouette(frame):
        crop = frame.crop(REGION)
        mask = Image.new("L", crop.size)
        mask.putdata([255 if max(abs(x-y) for x, y in zip(rgb, RED)) <= 8 else 0
                      for rgb in crop.getdata()])
        return mask.histogram()[255], mask.getbbox(), mask.tobytes()

    def move_inside():
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    move_inside()
    time.sleep(0.25)
    original = capture()
    area, box, original_pixels = silhouette(original)
    if area < 1200 or box is None:
        original.save(output / "actor-scale-bad-baseline.png")
        raise AssertionError(f"Original HarborMaster silhouette unavailable: {area}, {box}.")
    control = tuple(original.getpixel(p) for p in CONTROL)
    original.save(output / "actor-scale-baseline.png")

    def exercise(escape):
        label = "escape" if escape else "normal"
        _click(399, 552)
        time.sleep(0.25)
        _click(*door)
        move_inside()
        start = time.monotonic()
        observed = []
        consecutive = 0
        sent = None
        while len(observed) < 2 and time.monotonic() - start < 13:
            frame = capture()
            if tuple(frame.getpixel(p) for p in CONTROL) != control:
                frame.save(output / f"actor-scale-{label}-shift.png")
                raise AssertionError("Static Harbor probes changed; not a figure-only size change.")
            count, bounds, pixels = silhouette(frame)
            if not observed:
                # The red torso is centered above the same foot position and
                # is much smaller in both axes; a disappearing actor is not a pass.
                match = (bounds is not None and 0.1 * area < count < 0.6 * area
                         and (bounds[2]-bounds[0]) < 0.75 * (box[2]-box[0])
                         and (bounds[3]-bounds[1]) < 0.75 * (box[3]-box[1])
                         and abs((bounds[0]+bounds[2]) - (box[0]+box[2])) <= 22
                         and abs(bounds[3]-box[3]) <= 18)
            else:
                match = pixels == original_pixels
            consecutive = consecutive + 1 if match else 0
            if consecutive == 2:
                now = time.monotonic()
                observed.append({"time": round(now-start, 3), "red_pixels": count, "bounds": bounds})
                frame.save(output / f"actor-scale-{label}-{len(observed)}.png")
                consecutive = 0
                if escape and len(observed) == 1:
                    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
                    sent = time.monotonic()
                elif escape and now-sent > 1.65:
                    raise AssertionError("Escape did not restore the original size promptly.")
            time.sleep(0.08)
        if len(observed) != 2:
            capture().save(output / f"actor-scale-{label}-timeout.png")
            raise AssertionError(f"Missing visible phases for {label}: {observed}; latest {count}, {bounds}.")
        return observed

    normal = exercise(False)
    time.sleep(0.5)
    escape = exercise(True)
    if normal[1]["time"] - normal[0]["time"] < 2.4:
        raise AssertionError("The fixed size did not remain visible for the authored delay.")
    return {"original": {"red_pixels": area, "bounds": box}, "normal": normal, "escape": escape,
            "control_rgb": control}


def run(evidence):
    browser = json.loads((evidence / "browser-actor-scale.json").read_text())
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    if not browser["passed"] or hashes != browser["linked_sha256"]:
        raise ValueError("The unchanged browser-linked Lighthouse game is required.")
    outcome = play_lighthouse(game, evidence / "gameplay", reward_rgb=(255, 220, 75),
                              bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                              harbor_observer=observe)
    endings = [outcome["uninterrupted_native_ending_exit_code"], outcome["loaded_native_ending_exit_code"]]
    if not outcome["passed"] or endings != [0, 0]:
        raise AssertionError(f"Original Lighthouse endings changed: {endings}.")
    (evidence / "native-actor-scale.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": endings,
        **outcome["harbor_action_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
