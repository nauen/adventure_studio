"""Check readable text and actual acknowledgement in the exact Studio export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, run as play_station
from replay_station_authored_animation_marker import click


BODY = (393, 347, 629, 369)
FOLLOW_UP = (428, 236, 668, 269)


def observe(output, process):
    def screenshot():
        assert process.poll() is None, "Stock player terminated before dismissing the modal"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(first, second, region):
        return sum(ImageChops.difference(first.crop(region), second.crop(region)).convert("L").histogram()[20:])

    def ink(frame):
        return sum(red > 220 and green > 175 and blue < 115
                   for red, green, blue in frame.crop(BODY).getdata())

    def await_frame(label, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            seen = screenshot()
            if predicate(seen):
                seen.save(output / f"{label}.png")
                return seen
            time.sleep(.045)
        seen.save(output / f"{label}-missing.png")
        raise AssertionError(f"Native modal state not observed: {label}")

    baseline = screenshot()
    assert ink(baseline) < 10, "The banner text color already appears without the modal"
    click((232, 565))
    click(PANELS["status"][2])
    subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
    shown = await_frame("readable-banner", lambda frame: ink(frame) >= 100)
    time.sleep(.65)
    held = screenshot()
    assert changed(shown, held, BODY) < 10, "Modal did not wait for acknowledgement"
    assert changed(baseline, held, FOLLOW_UP) < 70, "Continuation started early"
    subprocess.run(["xdotool", "key", "Return"], check=True, timeout=5)
    continued = await_frame("after-return", lambda f: ink(f) < 10 and changed(baseline, f, FOLLOW_UP) >= 80)
    return {"readable_modal_pixels": ink(shown), "body_stable_before_return": True,
            "follow_up_after_return_pixels": changed(baseline, continued, FOLLOW_UP)}


def run(browser, output):
    report = json.loads((browser / "browser-modal-message.json").read_text())
    saved = browser / "station-modal-message.studio.json"
    archive = browser / "adventure.zip"
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == report["linked_sha256"]
    test = play_station(game, output / "modal", game / "project.json",
                        service_check_only=True, service_observer=observe)
    assert test["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-modal-message.json").write_text(json.dumps({
        **report, **test["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
