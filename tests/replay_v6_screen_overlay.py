"""Measure transparency, restoration and Escape using the actual Studio export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _push_terminal, run as lighthouse
from adventure_studio.scumm_launch import close_rgb, door_center
from gradio_browser_v6_screen_overlay import LINKED, RGB, SIZE, X, Y, mask


def observe(output, process, _note):
    left, top = 192 + 2 * X, 184 + 2 * Y
    box = left, top, left + 2 * SIZE, top + 2 * SIZE
    expected = [opaque for y in range(SIZE) for _ in range(2)
                for opaque in mask()[y * SIZE:(y + 1) * SIZE] for _ in range(2)]
    target = door_center(output, "reward-repeated")

    def snapshot():
        assert process.poll() is None, "ScummVM stopped during the image overlay"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def wait(label, condition, seconds=12):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            view = snapshot()
            if condition(view.crop(box)):
                view.save(output / ("screen-overlay-" + label + ".png"))
                return view.crop(box)
            time.sleep(.06)
        view.save(output / ("screen-overlay-" + label + "-missing.png"))
        raise AssertionError(f"Native image overlay did not reach {label}")

    baseline = wait("before", lambda _: True)
    originals = tuple(baseline.getdata())
    assert sum(not close_rgb(before, RGB, tolerance=8)
               for before, opaque in zip(originals, expected) if opaque) > 250

    def displayed(region):
        return all(close_rgb(pixel, RGB, tolerance=8) if opaque else pixel == before
                   for pixel, before, opaque in zip(region.getdata(), originals, expected))

    def restored(region):
        return ImageChops.difference(baseline, region).getbbox() is None

    _push_terminal(*target)
    wait("drawn", displayed)
    wait("normal-restored", restored)
    _push_terminal(*target)
    wait("visible-again", displayed)
    then = time.monotonic()
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    wait("escape-restored", restored, seconds=2.5)
    return {"opaque_pixels": sum(expected), "transparent_pixels": expected.count(False),
            "restored_exactly": True, "escape_restore_seconds": time.monotonic() - then}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run(output):
    browser = json.loads((output / "browser-overlay-report.json").read_text())
    saved, desktop, archive = (output / name for name in ("overlay.studio.json", "desktop.zip", "adventure.zip"))
    assert browser["passed"] and browser["reopen_width"] == 430
    assert digest(saved) == browser["saved_sha256"]
    assert digest(archive) == digest(desktop) == browser["archive_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    hashes = {name: digest(game / name) for name in LINKED}
    assert hashes == browser["linked_sha256"]
    report = lighthouse(game, output / "gameplay", reward_rgb=(255, 220, 75),
                        bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                        lighthouse_before_note_observer=observe)
    endings = [report["uninterrupted_native_ending_exit_code"], report["loaded_native_ending_exit_code"]]
    assert report["passed"] and endings == [0, 0]
    assert hashes == {name: digest(game / name) for name in LINKED}
    (output / "native-overlay-report.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": endings,
        **report["harbor_note_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
