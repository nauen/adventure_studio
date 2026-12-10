"""Observe live palette copy/swap and Escape before and after the swap."""
import os
import subprocess
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_launch import close_rgb
from lighthouse_palette_transfers_scenario import BASE, LIVE
from replay_lighthouse_room_palette_sets import CONTROL, PROBE

SLOTS = (PROBE, (254, 398), (566, 398))
CHANGED = (LIVE, BASE[1], BASE[2])
COPIED = (LIVE, LIVE, BASE[2])
SWAPPED = (LIVE, BASE[2], LIVE)


def observe_palette_transfers(output, process):
    def frame():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    control = frame().getpixel(CONTROL)

    def await_colors(label, expected, timeout=9):
        stop = time.monotonic() + timeout
        while time.monotonic() < stop:
            seen = frame()
            colors = tuple(seen.getpixel(point) for point in SLOTS)
            assert seen.getpixel(CONTROL) == control, "A neighbor changed"
            if all(close_rgb(pixel, target, 8) for pixel, target in zip(colors, expected, strict=True)):
                seen.save(output / (label + ".png"))
                return colors
            time.sleep(.045)
        seen.save(output / (label + "-missing.png"))
        raise AssertionError(f"{label}: observed {colors}, expected {expected}")

    def act(verb_bar):
        _click(*verb_bar)
        time.sleep(.25)
        _click(448, 400)
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def escape():
        subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)

    def reset():
        act((230, 534))
        await_colors("baseline-restored", BASE)

    await_colors("baseline", BASE)
    act((399, 552))
    await_colors("live-source", CHANGED)
    copied = await_colors("copied-with-source-unchanged", COPIED)
    swapped = await_colors("swapped", SWAPPED)
    time.sleep(3.5)
    reset()

    act((399, 552))
    await_colors("before-copy", CHANGED)
    escape()
    await_colors("escape-before-copy-and-swap", SWAPPED, timeout=1.8)
    reset()

    act((399, 552))
    await_colors("before-escape-swap-already-applied", SWAPPED)
    escape()
    # Do not let an immediate screenshot of a stale frame mask a double swap.
    time.sleep(.55)
    await_colors("escape-does-not-swap-again", SWAPPED, timeout=.9)
    reset()
    return {"copy": copied, "swap": swapped, "escape_before": True, "escape_after": True,
            "neighbor_unchanged": True}
