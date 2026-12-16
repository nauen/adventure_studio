"""Measure the movement timeline in the already-authored Studio game."""
import json
import os
from pathlib import Path
import re
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import ACTORS, PANELS, _measure_actor, run as station
from check_v6_named_native_inspection import extract
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS


def run(root):
    game = extract(root / "430.zip", root / "measure-game")

    def observe(folder, process):
        color, region, _, _ = ACTORS["robot"]
        log = folder / "scummvm.log"

        def markers():
            assert process.poll() is None
            return re.findall(r"DEBUG: (AS_ROBOT_DECISION_[A-Z]+)", log.read_text(errors="replace"))

        click(VERBS["Open"])
        click(PANELS["status"][2])
        start = time.monotonic()
        onset = None
        trace = []
        while time.monotonic() - start < 3.0:
            now = time.monotonic()
            if onset is None and "AS_ROBOT_DECISION_START" in markers():
                onset = now
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            pixels, x = _measure_actor(frame, region, color)
            trace.append((round(now - start, 3), pixels, x))
            time.sleep(.015)
        (root / "robot-motion.json").write_text(json.dumps({
            "marker_seconds": None if onset is None else round(onset - start, 3),
            "samples": trace,
        }, indent=2) + "\n")
        assert onset is not None, "No authored Open marker"
        assert any(pixels > 250 and x is not None and 75 < x < 270 for _, pixels, x in trace), trace
        assert any(pixels > 250 and x is not None and 38 < x < 76 for _, pixels, x in trace), trace
        return {"actual_motion_sampled": True}

    assert station(game, root / "measurement", game / "project.json", service_check_only=True,
                   service_observer=observe, engine_debug=True)["service_check_passed"]


if __name__ == "__main__":
    run(Path(sys.argv[1]))
