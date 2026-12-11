"""Run this on an authored Station 7 export with the text checkpoint fixture.

In Service / StatusPanel, Open sets the middle text position, Pull sets the
lower position, and LookAt shows SCOPE without overriding the position.
Use the normal Station 7 save/restart, not an edited checkpoint. This is
separate from the six-step immediate text proof.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, run as station
from replay_station_cue_capture import VERBS

POSITIONS = {"before-save": (168, 50), "after-save": (168, 78), "after-load": (168, 50)}


def move_cursor_away():
    subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)


def click_status(verb):
    _click(*VERBS[verb])
    time.sleep(.2)
    _click(*PANELS["status"][2])
    move_cursor_away()


def observe(output, process, stage, verb):
    def screen():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    move_cursor_away()
    time.sleep(.7)
    baseline = screen()
    x, y = POSITIONS[stage]
    bounds = (192 + 2*x-4, 184 + 2*y-4, 192 + 2*x+100, 184 + 2*y+24)
    alternate_y = 78 if y == 50 else 50
    alternate = (bounds[0], 184 + 2*alternate_y-4, bounds[2], 184 + 2*alternate_y+24)
    if verb != "LookAt":
        click_status(verb)
        time.sleep(.55)
    click_status("LookAt")

    def count(image, box):
        return ImageChops.difference(baseline.crop(box), image.crop(box)).convert("L").point(
            lambda n: 255 if n > 38 else 0).histogram()[255]

    tide = time.monotonic() + 8
    n = 0
    while time.monotonic() < tide:
        image = screen()
        correct, wrong = count(image, bounds), count(image, alternate)
        n = n + 1 if 100 <= correct <= 2200 and wrong < 60 else 0
        if n >= 3:
            image.save(output / (stage + ".png"))
            time.sleep(2.5)
            return {"expected_point": (x, y), "pixels": correct, "other_position_pixels": wrong}
        time.sleep(.07)
    screen().save(output / (stage + "-missing.png"))
    raise AssertionError((stage, correct, wrong))


def main(archive, output):
    output.mkdir(parents=True, exist_ok=True)
    game = output / "linked"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))

    # Station already makes a real global-menu save before opening the hatch,
    # then exits and restarts the game with that exact checkpoint for Escape.
    def before_save(p, proc):
        return observe(p, proc, "before-save", "Open")

    def after_save(p, proc):
        return observe(p, proc, "after-save", "Pull")

    def after_load(p, proc):
        # Do not set another style here. LookAt renders the value from Load.
        return observe(p, proc, "after-load", "LookAt")

    evidence = station(game, output / "native", game / "project.json", service_observer=before_save,
                       opened_hatch_observer=after_save, loaded_service_observer=after_load)
    assert evidence["passed"] and evidence["native_checkpoint_unchanged"], evidence
    assert evidence["native_both_endings_same_visible_consequence"], evidence
    (output / "text-layout-save-load.json").write_text(json.dumps({
        "passed": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "before": evidence["service_observation"], "changed": evidence["opened_hatch_observation"],
        "loaded": evidence["loaded_service_observation"],
        "checkpoint_sha256": evidence["native_pre_window_checkpoint_sha256"],
        "both_endings_passed": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
