"""Verify the exact linked game waits for a real marker, not a decoy."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb
from gradio_browser_v6_music_status import ZERO, ONE
from gradio_browser_v6_queued_music import BEAT, CONFIRMED, FOREIGN, PENDING
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, PULL, ROOF
from replay_station_v6_named_score import replay
from station_named_music_pcm import measure_window
from station_named_score_observer import LOOK, STATUS_OPEN, FINISHED


def observe(output, process):
    findings = {}

    def record(**values):
        findings.update(values)
        (output / "queued-music-observations.json").write_text(json.dumps(findings, indent=2) + "\n")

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

    value_colors = {0: ZERO, 1: ONE, 2: PENDING}

    def sample(label, value, *, resume_by=None):
        click(PULL)
        if resume_by is None:
            see(label + "-sample", FINISHED)
        else:
            # The input event immediately after Escape may still belong to
            # the cutscene. Reissue only while the scene's distinct tint
            # is visible; no automatic test pass at its natural end.
            until = resume_by
            tint = bytes.fromhex(CONFIRMED[1:])
            expected = bytes.fromhex(FINISHED[1:])
            next_input = time.monotonic() + .15
            while time.monotonic() < until and process.poll() is None:
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                rgb = frame.getpixel(ROOF)
                if close_rgb(rgb, expected, 8):
                    frame.save(output / (label + "-sample.png"))
                    break
                if time.monotonic() >= next_input and close_rgb(rgb, tint, 8):
                    click(PULL)
                    next_input = time.monotonic() + .15
                time.sleep(.025)
            else:
                raise AssertionError("Escape did not return ordinary input before the natural scene end")
        click(LOOK)
        reached = see(label + "-value", value_colors[value])
        record(**{label: value})
        return reached

    audio = output / "station-alarm.raw"
    rate = 44100
    position = lambda: audio.stat().st_size / (4 * rate)
    frequencies = tuple(440 * 2 ** ((note - 69) / 12) for note in (65, 60, 79, 83))

    def spectrum(start):
        end = time.monotonic() + 4
        while position() < start + .20:
            if time.monotonic() >= end or process.poll() is not None:
                raise AssertionError("Native audio did not fill measurement window")
            time.sleep(.025)
        return measure_window(audio.read_bytes(), start, start + .20, rate, frequencies)

    click(OPEN)
    first = see("base-theme-started", STATUS_OPEN)
    sample("unrequested", 0)
    click(CLOSE)
    marked = see("scene-entered-before-enqueue", CONFIRMED)
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    pending = sample("queued-on-escape", 2, resume_by=marked + 1.60)
    record(escape_input_resumed=True, queued_sample_observed_seconds=round(pending-marked, 3))
    click(OPEN, "alarm")
    wrong = see("foreign-song-started", FOREIGN)
    # The unrecognized MIDI text mark is at +1.5 s; the real marker of
    # the foreign asset is at +1 s. Neither may start our queued motif.
    time.sleep(max(0, max(first+2.35, wrong+1.3) - time.monotonic()))
    sample("after-both-decoys", 2)
    before = spectrum(position())
    record(before_audio=before)
    # C4 from the intentional foreign cue has a third harmonic near
    # the target's first MIDI note G5. Its own later B5 cannot come
    # from that harmonic; record its absence before the real marker.
    assert min(before[:2]) > 120 and before[3] < 200, before
    assert time.monotonic() - first < (BEAT-1)*.5 - .20
    # The expected start is keyed to the author-selected beat of a 120 BPM song.
    time.sleep(max(0, first+(BEAT-1)*.5+.25 - time.monotonic()))
    passed = sample("after-exact-marker", 1)
    after = spectrum(position())
    record(after_audio=after, cue_observed_seconds=round(passed-first, 3))
    assert 5.2 < passed - first < 7.2, (first, passed)
    assert after[0] > 120, after  # Source held note continues through the cue.
    time.sleep(max(0, first+(BEAT-1)*.5+4.65 - time.monotonic()))
    unique = spectrum(position())
    record(target_unique_note=unique)
    assert unique[3] > max(1000, before[3]*5), (before, unique)
    return findings


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:3]), observer=observe)
