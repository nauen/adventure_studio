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


def run_browser_archive(browser: Path, output: Path):
    from functools import partial
    from hashlib import sha256
    import json
    from zipfile import ZipFile

    from adventure_studio.scumm_station_probe import run
    from station_wait_room_cue_fixture import WARNING_SECONDS

    output.mkdir(parents=True, exist_ok=True)
    report = json.loads((browser / "browser-cue-waits.json").read_text())
    archive, saved = browser / "adventure.zip", browser / "station-cue-waits.studio.json"
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest() for name in (
        "tentacle.000", "tentacle.001")} == report["linked_sha256"]
    check = run(game, output / "timing", game / "project.json", service_check_only=True,
                service_observer=partial(observe, warning_seconds=WARNING_SECONDS))
    assert check["service_check_passed"]
    ends = run(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-cue-waits.json").write_text(json.dumps({
        **report, "observed": check["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    import sys

    run_browser_archive(Path(sys.argv[1]), Path(sys.argv[2]))
