"""Measure the live drawn rectangle and the original Lighthouse endings in stock ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, run as lighthouse
from adventure_studio.scumm_launch import close_rgb, door_center
from zipfile import ZipFile
from gradio_browser_v6_restore_rectangle import RECT

COLOR = (211, 210, 198)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def observer(output, process, _note):
    x, y, x2, y2, _ = RECT
    left, top, right, bottom = 192 + 2*x, 184 + 2*y, 192 + 2*(x2 + 1), 184 + 2*(y2 + 1)
    box = (left, top, right, bottom)
    reference = Image.open(output / "scummvm-reward-repeated.png").convert("RGB")
    assert not close_rgb(reference.getpixel((left, top)), COLOR, tolerance=8)
    target = door_center(output, "reward-repeated")
    _click(414, 534)
    time.sleep(.25)
    subprocess.run(["xdotool", "mousemove", *map(str, target), "sleep", ".15",
                    "click", "1", "mousemove", "10", "10"], check=True, timeout=5)

    until = time.monotonic() + 15
    img, area = reference, 0
    while process.poll() is None and time.monotonic() < until:
        img = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        area = sum(close_rgb(pixel, COLOR, tolerance=8) for pixel in img.crop(box).getdata())
        if area == (right - left) * (bottom - top):
            img.save(output / "scummvm-rectangle-drawn.png")
            border = [(left - 1, top), (right, top), (left, top - 1), (left, bottom)]
            assert all(img.getpixel(point) == reference.getpixel(point) for point in border)
            break
        time.sleep(.12)
    else:
        img.save(output / "scummvm-rectangle-missing.png")
        raise AssertionError(f"Native rectangle covers {area} pixels in expected area {box}")

    _click(420, 562)
    time.sleep(.25)
    subprocess.run(["xdotool", "mousemove", *map(str, target), "sleep", ".15",
                    "click", "1", "mousemove", "10", "10"], check=True, timeout=5)
    until = time.monotonic() + 10
    expected = reference.crop(box).tobytes()
    while process.poll() is None and time.monotonic() < until:
        img = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        if img.crop(box).tobytes() == expected:
            assert all(img.getpixel(point) == reference.getpixel(point) for point in border)
            img.save(output / "scummvm-rectangle-restored.png")
            return {"rectangle_pixels": area, "restored_pixels": area, "border_unchanged": True}
        time.sleep(.12)
    img.save(output / "scummvm-rectangle-restore-missing.png")
    raise AssertionError("The chosen rectangle did not return to the original background.")


def run(evidence):
    browser = json.loads((evidence / "browser-rectangle-report.json").read_text())
    archive, saved = evidence / "adventure.zip", evidence / "rectangle.studio.json"
    assert browser["passed"] and browser["reopen_width"] == 430
    assert digest(archive) == browser["archive_sha256"] and digest(saved) == browser["saved_sha256"]
    game, gameplay = evidence / "game", evidence / "gameplay"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(archive) as linked:
        for name in (*names, "project.json", "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    hashes = {name: digest(game / name) for name in names}
    assert hashes == browser["linked_sha256"]
    report = lighthouse(game, gameplay, reward_rgb=(255, 220, 75), bound_actor_rgb=(195, 40, 45),
                        bound_actor_region=(192, 184, 832, 472), lighthouse_before_note_observer=observer)
    endings = [report["uninterrupted_native_ending_exit_code"], report["loaded_native_ending_exit_code"]]
    assert report["passed"] and endings == [0, 0]
    assert hashes == {name: digest(game / name) for name in names}
    (evidence / "native-rectangle-report.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": endings,
        **report["harbor_note_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
