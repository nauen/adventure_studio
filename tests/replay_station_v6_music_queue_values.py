"""Observe exact (count, source, marker) values in unchanged ScummVM."""
import json
import os
from pathlib import Path
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb
from gradio_browser_v6_music_queue_values import CLEARED, FIRST_BEAT, READINGS
from gradio_browser_v6_queued_music import CONFIRMED
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, PULL, ROOF
from replay_station_v6_named_score import replay
from station_named_score_observer import LOOK, STATUS_OPEN, WAITING


def observe(output, process):
    findings = {}

    def record(**values):
        findings.update(values)
        (output / "music-queue-value-observations.json").write_text(json.dumps(findings, indent=2) + "\n")

    def click(verb, panel="status"):
        _click(*verb)
        _click(*PANELS[panel][2])

    def see(label, color):
        target = bytes.fromhex(color[1:])
        until = time.monotonic() + 4
        last = None
        while time.monotonic() < until and process.poll() is None:
            image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            last = image.getpixel(ROOF)
            if close_rgb(last, target, 8):
                image.save(output / (label + ".png"))
                return time.monotonic()
            time.sleep(.025)
        if last is not None:
            image.save(output / (label + "-missing.png"))
        raise AssertionError((label, target, last))

    def sample(label, count):
        click(PULL)
        # The saved fixture has one amber tint, then the three value reads.
        # The older music-status fixture also had a magenta completion step.
        see(label + "-sample", WAITING)
        click(LOOK)
        source, marker, color = READINGS[count]
        observed = see(label + "-value", color)
        record(**{label: (count, source, marker)})
        return observed

    click(OPEN)
    first = see("active-theme-started", STATUS_OPEN)
    sample("empty", 0)
    click(CLOSE)
    see("two-pending-starts", CONFIRMED)
    observed = sample("both-pending", 2)
    cue = first + (FIRST_BEAT - 1) * .5
    assert observed < cue, (observed - first, FIRST_BEAT)
    time.sleep(max(0, cue + .20 - time.monotonic()))
    sample("oldest-fired", 1)
    click(CLOSE, "alarm")
    see("remaining-entry-cleared", CLEARED)
    sample("empty-again", 0)
    return findings


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:3]), observer=observe)
