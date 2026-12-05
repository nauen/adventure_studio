"""Prove visible outfit transitions in the exact linked Station 7 export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, color_mask, run as play_station, _click
from station_runtime_costume_oracle import BLUE, ORANGE, TECH_REGION, verify_costume_transition


def observe(output, process):
    def park_cursor():
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def capture(label, wanted):
        deadline = time.monotonic() + 8
        frame = None
        while time.monotonic() < deadline and process.poll() is None:
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            # Wait for the in-game cursor, not just the X11 pointer. The
            # first native frame can still have the cursor covering the robot.
            cursor = color_mask(frame, (799, 216, 829, 248), (65, 129, 189), 8)
            if (cursor.histogram()[255] >= 30
                    and color_mask(frame, TECH_REGION, wanted, 8).histogram()[255] >= 900):
                frame.save(output / f"station-costume-{label}.png")
                return frame
            time.sleep(.15)
        if frame is None:
            raise AssertionError("ScummVM stopped before the costume could be observed.")
        frame.save(output / f"station-costume-{label}-timeout.png")
        raise AssertionError(f"Native Studio-authored outfit did not establish {label}.")

    def click_panel():
        _click(399, 552)
        time.sleep(.25)
        _click(*PANELS["status"][2])
        park_cursor()

    park_cursor()
    original = capture("original", ORANGE)
    click_panel()
    changed = capture("disguise", BLUE)
    time.sleep(1.0)
    settled = capture("settled", BLUE)
    click_panel()
    restored = capture("restored", ORANGE)
    verify_costume_transition(original, changed, settled, restored)
    return {"technician_pixels": [color_mask(frame, TECH_REGION, expected, 8).histogram()[255]
                                  for frame, expected in ((original, ORANGE), (changed, BLUE),
                                                          (settled, BLUE), (restored, ORANGE))]}


def run(evidence):
    browser = json.loads((evidence / "browser-runtime-costume.json").read_text())
    saved = evidence / "station-runtime-costume.studio.json"
    assert browser["passed"] and sha256(saved.read_bytes()).hexdigest() == browser["saved_sha256"]
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in (*names, "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    assert hashes == browser["linked_sha256"]
    outcome = play_station(game, evidence / "native", game / "project.json", service_observer=observe)
    endings = [outcome.get("normal_native_ending_exit_code"),
               outcome.get("loaded_native_ending_exit_code")]
    assert outcome["passed"] and endings == [0, 0]
    (evidence / "native-runtime-costume.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": endings, **outcome["service_observation"]
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
