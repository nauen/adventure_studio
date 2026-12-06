"""Observe the actual signed layer query in the unmodified Studio export."""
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


VERBS = {"Query": (232, 565), "Raise": (230, 534), "Lower": (399, 552)}
ROWS = {
    "normal": (428, 236, 668, 269),
    "positive": (428, 287, 668, 320),
    "negative": (428, 332, 668, 365),
}


def observe(output, process):
    def screenshot():
        assert process.poll() is None, "ScummVM stopped before reading the native layer"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(baseline, frame, region):
        return sum(ImageChops.difference(baseline.crop(region), frame.crop(region)).convert("L").histogram()[20:])

    def press(verb):
        click(VERBS[verb])
        click(PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    marks = {}
    for case, state_change in (("normal", None), ("positive", "Raise"), ("negative", "Lower")):
        if state_change:
            press(state_change)
            time.sleep(.8)
        baseline = screenshot()
        press("Query")
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            frame = screenshot()
            counts = {name: changed(baseline, frame, region) for name, region in ROWS.items()}
            if counts[case] >= 100:
                assert all(n < 20 for name, n in counts.items() if name != case), counts
                marks[case] = counts
                frame.save(output / f"{case}.png")
                break
            time.sleep(.08)
        else:
            frame.save(output / f"{case}-missing.png")
            raise AssertionError(f"{case}: no distinct result from the actual Actor layer: {counts}")
        deadline = time.monotonic() + 8
        while changed(baseline, screenshot(), ROWS[case]) >= 20:
            assert time.monotonic() < deadline, "Caption did not clear by itself"
            time.sleep(.08)
    return marks


def play(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-actor-layer-read.studio.json"
    report = json.loads((browser / "browser-actor-layer-read.json").read_text())
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    output.mkdir(parents=True, exist_ok=True)
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == report["linked_sha256"]
    service = play_station(game, output / "read", game / "project.json",
                           service_check_only=True, service_observer=observe)
    assert service["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-actor-layer-read.json").write_text(json.dumps({
        **report, "source_only": False, "marks": service["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")



if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
