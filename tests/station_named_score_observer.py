"""Pending game witness for synchronizing an interaction to a selected MIDI."""
from pathlib import Path
import os
import subprocess
import time

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, PULL, ROOF
from station_named_music_pcm import FREQUENCIES, measure_window

STATUS_OPEN, LAYER_READY, WAITING, FINISHED, STOPPED = (
    "#50aa91", "#3daaca", "#be843b", "#bb57ac", "#5a9a4f",
)

JUMP_CUE, SCAN_CUE = "#788bda", "#b69831"
LOOK = (337, 534)
EXTRA_FREQUENCIES = tuple(440 * 2 ** ((note - 69) / 12) for note in (83, 86))


def check_observations(first, second, third):
    """Check observable times, not incidental wall-time sleep boundaries."""
    assert 2.45 < first < 3.80, ("wrong song or missed beat", first)
    assert 0 <= second < 1.65, ("stopped song did not release wait", second)
    assert 0 <= third < 1.50, ("Escape did not settle the scene", third)
    return dict(named_beat_seconds=round(first, 3), stopped_release_seconds=round(second, 3),
                escape_release_seconds=round(third, 3))


def observe(output: Path, process):
    """Expected test data, all authored with normal actions:

    Status Open starts the first theme and marks STATUS_OPEN.
    Status Close starts a second 120 BPM theme. Alarm Open restarts this
    second theme and marks LAYER_READY, without touching the first one.
    Status Pull marks WAITING, waits on the second theme's seventh beat
    and marks FINISHED, with Escape enabled.
    Alarm Close stops only the second theme and marks STOPPED.
    Both themes are at least 12 seconds.
    """
    import json
    evidence = {}

    def record(**observed):
        evidence.update(observed)
        (output / "selected-score-observations.json").write_text(json.dumps(evidence, indent=2) + "\n")

    audio = output / "station-alarm.raw"
    rate = 44100
    position = lambda: audio.stat().st_size / (4 * rate)

    def spectrum(start):
        until = time.monotonic() + 4
        while position() < start+.35 and process.poll() is None:
            if time.monotonic() > until:
                raise AssertionError("Native audio did not fill measurement window")
            time.sleep(.025)
        return measure_window(audio.read_bytes(), start+.14, start+.34, rate, FREQUENCIES + EXTRA_FREQUENCIES)

    def action(verb, panel="status"):
        _click(*verb)
        _click(*PANELS[panel][2])

    def observation(label, color, *, duration=8):
        expected = bytes.fromhex(color[1:])
        until = time.monotonic() + duration
        while time.monotonic() < until and process.poll() is None:
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            rgb = frame.getpixel(ROOF)
            wall = time.monotonic()
            if close_rgb(rgb, expected, 8):
                frame.save(output / (label + ".png"))
                return wall
            time.sleep(.025)
        frame.save(output / (label + "-missing.png"))
        raise AssertionError((label, rgb, expected))

    action(OPEN)
    observation("first-score-started", STATUS_OPEN)
    time.sleep(2.0)  # Deliberately separate the two scores' musical clocks.
    action(CLOSE)
    start = observation("second-score-started", LAYER_READY)
    action(PULL)
    observation("wait-on-named-score", WAITING)
    visible = observation("after-named-seventh-beat", FINISHED)
    record(named_beat_seconds=round(visible-start, 3))
    action(LOOK, "alarm")
    observation("jump-on-the-second-score", JUMP_CUE)
    jumped = spectrum(position()+.40)
    assert jumped[4] > 100 and max(jumped[:2]) > 100, jumped

    action(LOOK)
    observation("scan-on-the-second-score", SCAN_CUE)
    scanned = spectrum(position()+.18)
    record(jump_amplitudes=jumped, scan_amplitudes=scanned)
    assert scanned[3] > 100 and scanned[4] < jumped[4] * .20 and max(scanned[:2]) > 100, (jumped, scanned)

    action(OPEN, "alarm")
    observation("second-score-restarted", LAYER_READY)
    two_playing = spectrum(position())
    # The ordinary v6 cutscene handles input separately. Stop and confirm
    # the chosen player before entering the skippable wait, so a misplaced
    # input during the cutscene cannot masquerade as stopping it.
    action(CLOSE, "alarm")
    observation("named-score-explicitly-stopped", STOPPED)
    after_stop = spectrum(position()+.25)
    record(playing_amplitudes=two_playing, stopped_amplitudes=after_stop)
    assert two_playing[2] > 100 and max(after_stop[:2]) > 100 and after_stop[2] < two_playing[2] * .12, (two_playing, after_stop)
    stopped_wait_start = time.monotonic()
    action(PULL)
    released = observation("inactive-score-does-not-block-wait", FINISHED, duration=3)
    record(stopped_release_seconds=round(released-stopped_wait_start, 3))

    action(OPEN, "alarm")
    observation("second-score-started-for-escape", LAYER_READY)
    action(PULL)
    observation("wait-before-escape", WAITING)
    time.sleep(.4)
    escape = time.monotonic()
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    settled = observation("escape-skips-named-wait", FINISHED, duration=3)
    record(escape_release_seconds=round(settled-escape, 3))
    return {**check_observations(visible-start, released-stopped_wait_start, settled-escape),
            "jumped_note": jumped[4], "scanned_held_note": scanned[3], "prior_jump_note_after_scan": scanned[4]}
