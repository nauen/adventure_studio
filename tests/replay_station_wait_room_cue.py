"""Check cue timing without inferring completion from a fixed scene pause."""
import os
from pathlib import Path
import subprocess
import time

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, close_rgb
from replay_station_authored_animation_marker import click
from station_wait_room_cue_fixture import (
    CONTINUED, NEUTRAL, RELAY_FINISHED, WARNING_FINISHED,
)

VERBS = {"Open": (230, 534), "Pull": (399, 552), "Close": (232, 565)}


def observe(output: Path, process, warning_seconds: int):
    def command(verb):
        click(VERBS[verb])
        click(PANELS["status"][2])

    def visible(label, color, within=12):
        expected = tuple(bytes.fromhex(color[1:]))
        deadline = time.monotonic() + within
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError("ScummVM exited during the cue-wait check")
            now = time.monotonic()
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if close_rgb(frame.getpixel((400, 192)), expected, 12):
                frame.save(output / f"{label}.png")
                return now
            time.sleep(.045)
        raise AssertionError(f"Did not observe {label} ({color}); last sample {frame.getpixel((400, 192))}")

    command("Pull")
    idle_started = time.monotonic()
    idle = visible("already-stopped", CONTINUED, 1.8) - idle_started

    command("Open")
    command("Close")
    start = visible("deadline-start", NEUTRAL)
    deadline = visible("deadline-finish", CONTINUED, 3.5) - start
    assert 1.6 <= deadline <= 3.2, f"Two-second wait took {deadline:.2f}s"
    visible("warning-keeps-running", WARNING_FINISHED, warning_seconds + 1)
    visible("relay-keeps-running", RELAY_FINISHED)

    command("Open")
    command("Pull")
    start = visible("natural-start", NEUTRAL)
    natural = visible("warning-finished-and-continued", CONTINUED, warning_seconds + 2) - start
    assert warning_seconds - 1.0 <= natural <= warning_seconds + .9, f"Wrong cue end: {natural:.2f}s"
    visible("unrelated-relay-ends-later", RELAY_FINISHED)

    command("Open")
    command("Pull")
    start = visible("skip-start", NEUTRAL)
    time.sleep(.20)
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    skipped = visible("skip-finish", CONTINUED, 1.8) - start
    assert skipped < 1.7, f"Escape waited {skipped:.2f}s"
    visible("skip-did-not-stop-warning", WARNING_FINISHED, warning_seconds + 1)
    visible("skip-did-not-stop-relay", RELAY_FINISHED)
    return {name: round(value, 2) for name, value in (
        ("already_stopped_seconds", idle), ("deadline_seconds", deadline),
        ("natural_seconds", natural), ("escape_seconds", skipped),
    )}
