"""Measure the continuous native blend and its Escape endpoint."""
import os
import subprocess
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_launch import close_rgb
from lighthouse_palette_transition_scenario import TARGET
from replay_lighthouse_room_palette_sets import CONTROL, PROBE

BASE = (120, 70, 180)


def observe_palette_transition(output, process):
    def frame():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    original = frame()
    control = original.getpixel(CONTROL)
    assert close_rgb(original.getpixel(PROBE), BASE, 8)
    original.save(output / "palette-before.png")

    def press():
        _click(399, 552)
        time.sleep(.25)
        _click(448, 400)
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def await_color(label, rule, timeout=13):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            view = frame()
            assert view.getpixel(CONTROL) == control, "Neighboring palette slot changed"
            rgb = view.getpixel(PROBE)
            if rule(rgb):
                view.save(output / (label + ".png"))
                return time.monotonic(), rgb
            time.sleep(.05)
        view.save(output / (label + "-missing.png"))
        raise AssertionError(f"Native palette stage not observed: {label}")

    def intermediate(rgb):
        return 40 <= rgb[0] <= 90 and 85 <= rgb[2] <= 145

    press()
    mid_time, midpoint = await_color("palette-midpoint", intermediate)
    end_time, target = await_color("palette-target", lambda rgb: close_rgb(rgb, TARGET, 7))
    assert end_time - mid_time >= .35, "The transition did not expose a distinct intermediate state"
    await_color("palette-restored", lambda rgb: close_rgb(rgb, BASE, 7))
    time.sleep(1.3)
    press()
    await_color("palette-escape-midpoint", intermediate)
    now = time.monotonic()
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    done, _ = await_color("palette-escape-restored", lambda rgb: close_rgb(rgb, BASE, 7), timeout=1.5)
    return {"midpoint": midpoint, "target": target, "escape_restored_seconds": done - now, "neighbor_preserved": True}
