"""Measure the actual technician costume, not a room pixel of the same hue."""

import json
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import ACTORS, PANELS, _click, color_mask, run as play_station

REGION = (232, 308, 280, 350)
# Fixed Service actor position (screen X 768); exclude moving Ego farther left.
ROBOT_REGION = (740, 400, 798, 454)
ORANGE = (230, 120, 45)
SIGNAL = (220, 35, 65)


def observe(output, process):
    def capture():
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def park_cursor():
        # A move outside the ScummVM canvas can leave its software crosshair
        # at the old game coordinate. Park inside the room, away from both actors.
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    park_cursor()
    time.sleep(0.25)
    frame = capture()
    robot = frame.crop(ROBOT_REGION)
    if color_mask(frame, ROBOT_REGION, ACTORS["robot"][0], 8).histogram()[255] < 900:
        raise AssertionError("The fixed control region does not contain the visible robot.")
    frame.save(output / "station-uniform-baseline.png")
    baseline = color_mask(frame, REGION, ORANGE, 8)
    if baseline.histogram()[255] < 900 or color_mask(frame, REGION, SIGNAL, 8).getbbox() is not None:
        raise AssertionError("The original technician uniform did not establish the fixed witness.")

    def exercise(skip):
        mode = "escape" if skip else "normal"
        _click(399, 552)
        time.sleep(0.25)
        _click(*PANELS["status"][2])
        park_cursor()
        start = time.monotonic()
        observed = []
        transitions = {}
        streak = 0
        while len(observed) < 2 and time.monotonic() - start < 14:
            if process.poll() is not None:
                raise RuntimeError(f"ScummVM stopped during the {mode} uniform interaction.")
            image = capture()
            if image.crop(ROBOT_REGION).tobytes() != robot.tobytes():
                image.save(output / f"station-uniform-{mode}-control-mismatch.png")
                raise AssertionError("The robot's pixels changed inside the fixed control crop.")
            from collections import Counter
            swatch = image.crop(REGION)
            visible_torso = Counter(rgb for rgb, keep in zip(swatch.getdata(), baseline.getdata()) if keep)
            signature = str(visible_torso.most_common(5))
            if signature not in transitions:
                transitions[signature] = round(time.monotonic() - start, 3)
                image.save(output / f"station-uniform-{mode}-trace-{len(transitions):02d}.png")
                (output / f"station-uniform-{mode}-trace.json").write_text(json.dumps(transitions, indent=2))
            mask = color_mask(image, REGION, SIGNAL if not observed else ORANGE, 8)
            if mask.tobytes() == baseline.tobytes():
                streak += 1
                if streak == 2:
                    observed.append(round(time.monotonic() - start, 3))
                    streak = 0
                    image.save(output / f"station-uniform-{mode}-{len(observed)}.png")
                    if skip and len(observed) == 1:
                        subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
            else:
                streak = 0
            time.sleep(0.08)
        if len(observed) != 2:
            capture().save(output / f"station-uniform-{mode}-timeout.png")
            raise AssertionError(f"Original costume silhouette did not change and return in {mode}: {observed}")
        return observed

    normal = exercise(False)
    time.sleep(0.4)
    escaped = exercise(True)
    if normal[1] - normal[0] < 2.45 or escaped[1] - escaped[0] > 1.6:
        raise AssertionError("Escape did not establish the same final costume color promptly.")
    return {"normal": normal, "escape": escaped, "original_silhouette_pixels": baseline.histogram()[255]}


def run(evidence):
    browser = json.loads((evidence / "studio-service-actor-costume-color.json").read_text())
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    if not browser["passed"] or hashes != browser["linked_sha256"]:
        raise ValueError("The exact Studio-service-linked game is required.")
    outcome = play_station(game, evidence / "gameplay", game / "project.json", service_observer=observe)
    endings = [outcome.get("normal_native_ending_exit_code"), outcome.get("loaded_native_ending_exit_code")]
    if not outcome["passed"] or endings != [0, 0]:
        raise AssertionError(f"The original endings did not both pass: {endings}")
    (evidence / "native-actor-costume-color.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": endings, **outcome["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
