"""Observe the two live costumes and both endings from the exact Chrome export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from station_animation_marker_fixture import (
    FRAME_COLORS, NEUTRAL_COLOR, RESULT_COLORS, UPPER_BOUND_FALLBACK,
)


def click(point):
    subprocess.run(["xdotool", "mousemove", *map(str, point)], check=True, timeout=5)
    time.sleep(.10)
    subprocess.run(["xdotool", "click", "1"], check=True, timeout=5)


def witness(output, proc):
    # The fixture stands to the right of the wall mask with no actor
    # crossing its central patch, and neither palette changes nor verb
    # clicks affect that patch. Only Close changes the sampled ceiling.
    sprite = (640, 400)
    ceiling = (400, 192)
    status = PANELS["status"][2]
    screen = os.environ["DISPLAY"]

    def wait_for(label, point, rgb, duration=12):
        started = time.monotonic()
        measured = None
        while time.monotonic() - started < duration:
            assert proc.poll() is None, "ScummVM exited while measuring the service beacon"
            image = ImageGrab.grab(xdisplay=screen).convert("RGB")
            measured = image.getpixel(point)
            if close_rgb(measured, rgb, 12):
                image.save(output / f"{label}.png")
                return measured
            time.sleep(.05)
        raise AssertionError(f"{label}: expected {rgb} at {point}, got {measured}")

    def command(verb):
        click(verb)
        click(status)

    close = (232, 565)
    command(close)  # Walk to the shared panel before starting either timer.
    initial = wait_for("before-initial", ceiling, RESULT_COLORS[0])
    output_data = {"before_initial": initial}
    for name, start in (("fast", (230, 534)), ("slow", (399, 552))):
        command(start)
        wait_for(f"{name}-neutral", ceiling, NEUTRAL_COLOR)
        early_pose = wait_for(f"{name}-reset", sprite, FRAME_COLORS[0])
        command(close)
        early_result = wait_for(f"{name}-before", ceiling, RESULT_COLORS[0])
        started = time.monotonic()
        late_pose = wait_for(f"{name}-second-marker", sprite, FRAME_COLORS[2])
        elapsed = time.monotonic() - started
        command(close)
        late_result = wait_for(f"{name}-after", ceiling, RESULT_COLORS[1])
        output_data[name] = {"early_pose": early_pose, "late_pose": late_pose,
                             "early_result": early_result, "late_result": late_result,
                             "observed_seconds_to_second_marker": round(elapsed, 2)}
    click(close)
    click(PANELS["alarm"][2])
    output_data["upper_bound_fallback"] = wait_for("uint16-fallback", ceiling, UPPER_BOUND_FALLBACK)
    # The second run must enter a distinct, longer real animation state.
    assert output_data["slow"]["observed_seconds_to_second_marker"] > 1.5 * output_data["fast"][
        "observed_seconds_to_second_marker"]
    return output_data


def run(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    report = json.loads((browser / "browser-animation-marker.json").read_text())
    archive = browser / "adventure.zip"
    saved = browser / "station-animation-marker.studio.json"
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as links:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(links.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest() for name in (
        "tentacle.000", "tentacle.001")} == report["linked_sha256"]

    marker = play_station(game, output / "markers", game / "project.json",
                          service_check_only=True, service_observer=witness)
    assert marker["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-animation-marker.json").write_text(json.dumps({
        **report, "marker_observations": marker["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
