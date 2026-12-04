"""Measure the displayed sprite and its real relocated click target in stock ScummVM."""
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click


OLD = (160, 64)
NEW = (104, 64)
SWITCH = (224, 100)
LAMP = (57, 222, 90)


def count_sprite_pixels(frame, room_position):
    x, y = room_position
    left, top = 192 + 2 * x, 184 + 2 * y
    crop = frame.crop((left, top, left + 32, top + 32)).convert("RGB")
    return sum(max(abs(a - b) for a, b in zip(pixel, LAMP)) <= 9
               for pixel in crop.getdata())


def observe(output, process):
    def screenshot():
        if process.poll() is not None:
            raise RuntimeError("The original Lighthouse game exited during the movement probe.")
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def click_open(location):
        _click(237, 534)
        time.sleep(.35)
        x, y = location
        _click(192 + 2 * x + 16, 184 + 2 * y + 16)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def verify(label, at_new_position, stable_seconds=0):
        end = time.monotonic() + 10
        stable_since = None
        while time.monotonic() < end:
            frame = screenshot()
            counts = {name: count_sprite_pixels(frame, point)
                      for name, point in (("old", OLD), ("new", NEW))}
            active, other = ("new", "old") if at_new_position else ("old", "new")
            if counts[active] >= 600 and counts[other] < 12:
                stable_since = stable_since or time.monotonic()
                if time.monotonic() - stable_since >= stable_seconds:
                    frame.save(output / f"lighthouse-movable-lamp-{label}.png")
                    return counts
            else:
                stable_since = None
            time.sleep(.1)
        frame.save(output / f"lighthouse-movable-lamp-{label}-last.png")
        raise AssertionError(f"{label}: expected the original sprite at {active}, saw {counts}")

    baseline = verify("baseline", False)
    click_open(SWITCH)
    moved = verify("moved", True)
    click_open(OLD)
    old_miss = verify("old-hitbox-miss", True, stable_seconds=1.5)
    click_open(NEW)
    restored = verify("new-hitbox-hit", False)
    return {"baseline": baseline, "moved": moved, "old_miss": old_miss, "restored": restored}


if __name__ == "__main__":
    with Image.open(Path(sys.argv[1])) as reference:
        values = [count_sprite_pixels(reference, point) for point in (OLD, NEW)]
    assert values == [784, 0], values
    print(values)
