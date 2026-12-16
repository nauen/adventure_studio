"""Measure the new pointer on the exact browser-linked game in stock ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import run as play_station

AREA = (218, 198, 288, 268)


def observe(output, process):
    def image(point, label):
        assert process.poll() is None
        subprocess.run(["xdotool", "mousemove", *map(str, point)], check=True, timeout=5)
        time.sleep(.16)
        frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        frame.save(output / (label + ".png"))
        return frame.crop(AREA)

    near = image((250, 232), "custom-pointer-near")
    far = image((680, 225), "custom-pointer-far")
    delta = ImageChops.difference(near, far)
    bounds, pixels = delta.getbbox(), sum(p != (0, 0, 0) for p in delta.getdata())
    assert bounds == (18, 28, 42, 52), (bounds, pixels)
    # Two authored opaque shapes occupy 53 logical pixels, at stock 2x.
    # The rest of the 16x16 frame remains see-through.
    assert pixels == 212, (bounds, pixels)
    return {"bbox": bounds, "opaque_screen_pixels": pixels}


def run(browser, output):
    browser_report = json.loads((browser / "browser-pointer.json").read_text())
    project, archive = browser / "desktop.studio.json", browser / "desktop.zip"
    assert sha256(project.read_bytes()).hexdigest() == browser_report["project_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == browser_report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in (*browser_report["linked_sha256"], "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in browser_report["linked_sha256"]} == browser_report["linked_sha256"]
    report = play_station(game, output / "trace", game / "project.json",
                          service_observer=observe, park_custom_cursor=True)
    assert report["passed"] and report["native_both_endings_same_visible_consequence"] and report["native_checkpoint_unchanged"]
    (output / "native-pointer.json").write_text(json.dumps({
        **browser_report, "pointer": report["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
