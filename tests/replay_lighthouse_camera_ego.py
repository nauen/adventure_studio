"""Prove the camera tracks input, rather than only recentering once."""
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _walk_click
from replay_lighthouse_camera_cut import run


def observe(viewport, output, process, door):
    def sample(label, matches, timeout=9):
        trace = []
        end = time.monotonic() + timeout
        while time.monotonic() < end and process.poll() is None:
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
            value = viewport.read(frame)
            if value is not None and (not trace or value != trace[-1]):
                trace.append(value)
            if value is not None and matches(value):
                frame.save(output / f"camera-player-{label}.png")
                return trace
        frame.save(output / f"camera-player-{label}-last.png")
        raise AssertionError(f"{label}: measured camera trace {trace}")

    def begin():
        _click(414, 562)  # Pull
        time.sleep(.25)
        _click(*door)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def verify_tracking(label):
        # The click lies within the first legal walkbox, beyond the right
        # tracking threshold. Then walk left to reset the original viewpoint.
        _walk_click(802, 452)
        outgoing = sample(f"{label}-moving-right", lambda x: x >= 208)
        # From the currently shifted view, a click on its left edge is still
        # within the same walkbox and puts the player back under the trigger.
        _walk_click(238, 452)
        incoming = sample(f"{label}-moving-left", lambda x: x == 160)
        return [outgoing, incoming]

    sample("baseline", lambda x: x == 160)
    begin()
    normal_cut = sample("cutaway", lambda x: x == 480)
    normal_return = sample("normal-return", lambda x: x == 160)
    time.sleep(.6)
    normal_walk = verify_tracking("normal")
    time.sleep(2)
    begin()
    skip_cut = sample("before-escape", lambda x: x == 480)
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    skip_return = sample("escape-return", lambda x: x == 160, timeout=2.5)
    time.sleep(.6)
    skip_walk = verify_tracking("escape")
    return {"normal_cut": normal_cut, "normal_return": normal_return, "normal_walk": normal_walk,
            "escape_cut": skip_cut, "escape_return": skip_return, "escape_walk": skip_walk}



if __name__ == "__main__":
    run(Path(sys.argv[1]), observer=observe, proof="camera-ego")
