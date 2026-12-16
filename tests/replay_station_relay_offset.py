"""Playback verifies both sides of the tolerance on the exact Studio download."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import ITEMS, PANELS, run as play_station
from replay_station_authored_animation_marker import click
from replay_station_v6_costume_preload import LINKED
from station_relay_offset_fixture import CASES


OBJECTS = {"StatusPanel": PANELS["status"][2], "AlarmPanel": PANELS["alarm"][2], "Relay": ITEMS["relay"][2]}
VERBS = {"Open": (230, 534), "Close": (232, 565), "Pull": (399, 552), "LookAt": (335, 534)}
# Classic viewport origin (192,184), scale 2, authored (188,y).
REGIONS = {"synchronized": (564, 224, 824, 246), "gap-four": (564, 258, 824, 280),
           "unmeasured": (564, 292, 824, 314)}


def observe(output, process):
    def screenshot():
        assert process.poll() is None, "ScummVM stopped while observing the tolerance"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def command(verb, obj):
        click(VERBS[verb])
        click(OBJECTS[obj])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def ink(frame, box):
        return sum(px == (65, 129, 189) for px in frame.crop(box).getdata())

    click(OBJECTS["StatusPanel"])
    time.sleep(2)
    baseline = screenshot()
    origin = {name: ink(baseline, box) for name, box in REGIONS.items()}

    def counts(frame):
        return {name: ink(frame, box) - origin[name] for name, box in REGIONS.items()}

    def read(label, wanted):
        command("LookAt", "StatusPanel")
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            frame = screenshot()
            values = counts(frame)
            if values[wanted] >= 100:
                assert all(n < 50 for k, n in values.items() if k != wanted), values
                frame.save(output / f"{label}-{wanted}.png")
                clear_at = time.monotonic() + 8
                while time.monotonic() < clear_at:
                    if counts(screenshot())[wanted] < 35:
                        return values
                    time.sleep(.05)
                raise AssertionError(f"{label}: notice did not clear")
            time.sleep(.05)
        frame.save(output / f"{label}-missing.png")
        raise AssertionError(f"{label}: expected {wanted}; observed {values}")

    seen = []
    for obj, verb, reading, gap, allowed in CASES:
        command(verb, obj)
        # Relay is at the other end of the service walkway. Let the ordinary
        # action reach it before issuing the next verb; the sentinel proves
        # that the stimulus ran and prevents a stale prior result from passing.
        time.sleep(2.2)
        before = read(f"signal-{reading}-before", "unmeasured")
        command("Pull", "StatusPanel")
        time.sleep(.7)
        after = read(f"signal-{reading}-after", "synchronized" if allowed else "gap-four")
        seen.append({"signal": reading, "expected_gap": gap, "released": allowed,
                     "reset_witness": before, "result_witness": after})
    return seen


def run(browser, output):
    report = json.loads((browser / "browser-v6-station-relay-offset.json").read_text())
    project, archive = browser / "station-relay-offset.studio.json", browser / "adventure.zip"
    assert sha256(project.read_bytes()).hexdigest() == report["project_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest() for name in LINKED} == report["linked_sha256"]
    focused = play_station(game, output / "relay", game / "project.json", service_check_only=True, service_observer=observe)
    assert focused["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-v6-station-relay-offset.json").write_text(json.dumps({
        **report, "observed": focused["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
