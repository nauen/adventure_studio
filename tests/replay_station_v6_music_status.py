"""Measure the authored status from one song while another continues."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb
from gradio_browser_v6_music_status import ZERO, ONE, OTHER
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, PULL, ROOF
from replay_station_v6_named_score import replay
from station_named_music_pcm import FREQUENCIES, measure_window
from station_named_score_observer import LOOK, STATUS_OPEN, LAYER_READY, WAITING, FINISHED, STOPPED


def observe(output, process):
    findings = {}

    def record(**values):
        findings.update(values)
        (output / "selected-score-status.json").write_text(json.dumps(findings, indent=2) + "\n")

    def click(verb, panel="status"):
        _click(*verb)
        _click(*PANELS[panel][2])

    def see(label, color, seconds=4):
        target = bytes.fromhex(color[1:])
        limit = time.monotonic() + seconds
        last = None
        while time.monotonic() < limit and process.poll() is None:
            image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            last = image.getpixel(ROOF)
            if close_rgb(last, target, 8):
                image.save(output / (label + ".png"))
                return time.monotonic()
            time.sleep(.025)
        if last is not None:
            image.save(output / (label + "-missing.png"))
        raise AssertionError((label, target, last))

    def sample(label, value, *, escape=False):
        click(PULL)
        see(label + "-waiting", WAITING)
        if escape:
            start = time.monotonic()
            subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
        finished = see(label + "-finished", FINISHED)
        if escape:
            assert finished - start < 1.5, (label, finished - start)
        click(LOOK)
        see(label + "-value", ONE if value == 1 else ZERO)
        record(**{label: value})

    audio = output / "station-alarm.raw"
    rate = 44100
    position = lambda: audio.stat().st_size / (4 * rate)

    def spectrum(start):
        end = time.monotonic() + 4
        while position() < start + .20:
            if time.monotonic() >= end or process.poll() is not None:
                raise AssertionError("Native audio did not fill measurement window")
            time.sleep(.025)
        return measure_window(audio.read_bytes(), start, start + .20, rate, FREQUENCIES)

    click(OPEN)
    see("base-theme-started", STATUS_OPEN)
    click(LOOK)
    see("unmeasured-sentinel", OTHER)
    sample("before-start", 0)
    click(CLOSE)
    see("chosen-theme-started", LAYER_READY)
    both = spectrum(position() + .30)
    assert max(both[:2]) > 100 and both[2] > 1000, both
    record(two_tracks_audio=both)
    sample("while-playing", 1, escape=True)
    click(CLOSE, "alarm")
    see("chosen-theme-stopped", STOPPED)
    stop = position()
    after_stop = [spectrum(stop + delay) for delay in (.30, .65)]
    record(after_stop_audio=after_stop)
    # A synth's release tail is not continued playback. Compare two
    # sustained windows against the actual selected note before stopping;
    # the other theme must stay audible in both windows.
    assert all(max(levels[:2]) > 100 and levels[2] < both[2] * .12
               for levels in after_stop), (both, after_stop)
    sample("after-stopping-only-chosen", 0, escape=True)
    return findings


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:3]), observer=observe)
