"""Play the additional mouse and keyboard action from the exact Studio download."""
from hashlib import sha256
import json
import os
from pathlib import Path
from subprocess import run
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station

SCAN_BUTTON = (236, 577)
LEGACY_CLOSE = (232, 565)
ROOF = (400, 192)
VERB_REGION = (212, 572, 278, 584)


def witness(output, process):
    def take():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def color(name, expected):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            image = take()
            rgb = image.getpixel(ROOF)
            if close_rgb(rgb, expected, 10):
                image.save(output / f"{name}.png")
                return list(rgb)
            time.sleep(.045)
        image = take()
        image.save(output / f"{name}-missing.png")
        raise AssertionError(f"{name}: roof remained {image.getpixel(ROOF)}, expected {expected}")

    def target():
        time.sleep(.15)
        _click(*PANELS["status"][2])
        run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    before = take()
    assert close_rgb(before.getpixel(ROOF), (39, 49, 62), 10), before.getpixel(ROOF)
    before.save(output / "added-action-visible.png")
    # Default Station verb ink is palette entry 6. The region below Close
    # had no verb ink until the extra action was rendered.
    label = before.crop(VERB_REGION)
    visible = sum(count for count, value in label.getcolors(1000)
                  if close_rgb(value, (123, 68, 180), 10))
    assert visible >= 100, f"New action's label was not drawn in the bottom row: {visible}"
    _click(*SCAN_BUTTON)
    target()
    click = color("added-action-by-mouse", (138, 178, 67))
    _click(*LEGACY_CLOSE)
    target()
    close = color("old-close-still-distinct", (48, 250, 240))
    run(["xdotool", "key", "z"], check=True, timeout=5)
    target()
    key = color("added-action-by-key", (138, 178, 67))
    return {"visible_verb_pixels": visible, "mouse": click, "close": close, "key": key}


def verify(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((browser / "browser-custom-verb.json").read_text())
    project = browser / "station-custom-verb.studio.json"
    archive = browser / "adventure.zip"
    assert metadata["passed"] and metadata["mobile_fresh_reopen"]
    assert sha256(project.read_bytes()).hexdigest() == metadata["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == metadata["archive_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    for name in ("tentacle.000", "tentacle.001"):
        assert sha256((game / name).read_bytes()).hexdigest() == metadata["linked_sha256"][name]
    scoped = play_station(game, output / "new-action", game / "project.json",
                          service_check_only=True, service_observer=witness)
    assert scoped["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-custom-verb.json").write_text(json.dumps({
        **metadata, "observation": scoped["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
