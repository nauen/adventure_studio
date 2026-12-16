"""The regular Studio export draws a legal value on the normal and Escape paths."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, run as play_station
from replay_station_authored_animation_marker import click
from station_random_value_contract import random_fixture


VALUES = tuple(str(value) for value, _, _ in random_fixture())
REGIONS = dict(zip(VALUES, ((428, 236, 668, 269), (428, 287, 668, 320), (428, 332, 668, 365))),
               **{"not-drawn": (428, 384, 668, 417)})
VERBS = {"reset": (230, 534), "draw": (232, 565), "read": (399, 552)}


def observe(output, process):
    def screenshot():
        assert process.poll() is None, "ScummVM stopped during the random draw"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(first, second, region):
        return sum(ImageChops.difference(first.crop(region), second.crop(region)).convert("L").histogram()[20:])

    def press(verb):
        click(VERBS[verb])
        click(PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def read(label):
        baseline = screenshot()
        press("read")
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline:
            seen = screenshot()
            counts = {name: changed(baseline, seen, r) for name, r in REGIONS.items()}
            hits = [name for name, n in counts.items() if n >= 100]
            if hits:
                assert len(hits) == 1, f"The single reply overlaps another measurement: {counts}"
                value = hits[0]
                seen.save(output / f"{label}-{value}.png")
                clear_at = time.monotonic() + 6
                while changed(baseline, screenshot(), REGIONS[value]) >= 40:
                    assert time.monotonic() < clear_at, "The reply did not clear by itself"
                    time.sleep(.10)
                return value
            time.sleep(.065)
        seen.save(output / f"{label}-missing.png")
        raise AssertionError(f"No native response in the four regions: {counts}")

    # Ego starts near the service entrance, not at the panel. Wait for
    # the initial walk before sending Pull, which replaces a pending verb.
    press("reset")
    time.sleep(2.2)
    assert read("initial-control") == "not-drawn"
    draws = []
    zero_based = VALUES[0] == "0"
    for attempt in range(24 if zero_based else 13):
        press("reset")
        time.sleep(.42)
        press("draw")
        if attempt == 0:
            time.sleep(3.7)
            path = "normal"
        else:
            time.sleep(.40)
            subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
            time.sleep(.6)
            path = "escape"
        observed = read(f"{path}-{attempt:02d}")
        assert observed in VALUES, f"The {path} did not commit a valid draw: {observed}"
        draws.append({"path": path, "value": int(observed)})
        if zero_based and attempt > 0 and {row["value"] for row in draws} == set(map(int, VALUES)):
            break
    actual = {row["value"] for row in draws}
    if zero_based:
        assert actual == set(map(int, VALUES)), f"Not all zero-based values observed: {actual}"
    else:
        assert len(actual) >= 2, "All native draws were identical"
    return draws


def run(browser, output):
    report = json.loads((browser / "browser-random-value.json").read_text())
    saved = browser / "station-random-value.studio.json"
    archive = browser / "adventure.zip"
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert report.get("bounds", [-2, 0]) == [int(VALUES[0]), int(VALUES[-1])]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == report["linked_sha256"]
    result = play_station(game, output / "draw-and-read", game / "project.json",
                          service_check_only=True, service_observer=observe)
    assert result["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-random-value.json").write_text(json.dumps({
        **report, "draws": result["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
