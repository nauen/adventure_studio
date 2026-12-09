"""Both pending scores clear, the active score continues, and one can be requeued."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb
from gradio_browser_v6_cancel_music_queue import CLEARING, ONE_PENDING, REQUEUE_BEAT
from gradio_browser_v6_music_status import ONE, ZERO
from gradio_browser_v6_queued_music import PENDING, CONFIRMED, FOREIGN
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, PULL, ROOF
from replay_station_v6_named_score import replay
from station_named_music_pcm import measure_window
from station_named_score_observer import LOOK, STATUS_OPEN, FINISHED


def observe(output, process):
    findings = {}

    def record(**values):
        findings.update(values)
        (output / "cancel-music-queue-observations.json").write_text(json.dumps(findings, indent=2) + "\n")

    def click(verb, panel="status"):
        _click(*verb)
        _click(*PANELS[panel][2])

    def see(label, color, *, deadline=None, resume_tint=None):
        target = bytes.fromhex(color[1:])
        until = deadline or (time.monotonic() + 4)
        retry = time.monotonic() + .15
        last = None
        while time.monotonic() < until and process.poll() is None:
            image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            last = image.getpixel(ROOF)
            if close_rgb(last, target, 8):
                image.save(output / (label + ".png"))
                return time.monotonic()
            if resume_tint and time.monotonic() >= retry and close_rgb(last, bytes.fromhex(resume_tint[1:]), 8):
                click(PULL)
                retry = time.monotonic() + .15
            time.sleep(.025)
        if last is not None:
            image.save(output / (label + "-missing.png"))
        raise AssertionError((label, target, last))

    result = {(0, 0): ZERO, (2, 2): PENDING, (2, 0): ONE_PENDING, (1, 0): ONE}

    def sample(label, pair, *, resume_by=None):
        click(PULL)
        see(label + "-sample", FINISHED, deadline=resume_by, resume_tint=CLEARING if resume_by else None)
        click(LOOK)
        observed = see(label + "-value", result[pair])
        record(**{label: pair})
        return observed

    audio = output / "station-alarm.raw"
    rate = 44100
    position = lambda: audio.stat().st_size / (4 * rate)
    frequencies = tuple(440 * 2 ** ((note - 69) / 12) for note in (65, 60, 79))

    def spectrum(start):
        end = time.monotonic() + 4
        while position() < start + .20:
            if time.monotonic() >= end or process.poll() is not None:
                raise AssertionError("Native audio did not fill measurement window")
            time.sleep(.025)
        return measure_window(audio.read_bytes(), start, start + .20, rate, frequencies)

    click(OPEN)
    first = see("active-theme-started", STATUS_OPEN)
    sample("unrequested", (0, 0))
    click(CLOSE)
    see("two-pending-starts", CONFIRMED)
    sample("before-cancel", (2, 2))
    click(CLOSE, "alarm")
    clearing = see("cancellation-scene-entered", CLEARING)
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    settled = sample("after-cancel-on-escape", (0, 0), resume_by=clearing + 1.60)
    record(clear_observed_seconds=round(settled-clearing, 3))
    before = spectrum(position())
    record(before_audio=before)
    assert before[0] > 120 and max(before[1:]) < 500, before

    click(OPEN, "alarm")
    see("one-track-requeued", FOREIGN)
    sample("one-requeued", (2, 0))
    time.sleep(max(0, first+6.85-time.monotonic()))
    sample("after-both-cancelled-markers", (2, 0))
    assert time.monotonic() - first < (REQUEUE_BEAT-1)*.5 - .20
    time.sleep(max(0, first+(REQUEUE_BEAT-1)*.5+.18-time.monotonic()))
    arrived = sample("after-new-marker", (1, 0))
    after = spectrum(position())
    record(after_audio=after, restarted_seconds=round(arrived-first, 3))
    assert after[0] > 120 and after[1] < 500 and after[2] > max(1000, before[2]*5), (before, after)
    return findings


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:3]), observer=observe)
