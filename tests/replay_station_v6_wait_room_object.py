"""Measure the authored wait and its deadline in the exact mobile-exported game."""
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
from replay_station_v6_verb_icons import NOTICE


def observe(out, process):
    def xdo(*args):
        subprocess.run(["xdotool", *map(str, args)], check=True, timeout=5)

    def act(verb, panel="status"):
        xdo("mousemove", *verb, "sleep", ".12", "click", 1, "sleep", ".14",
            "mousemove", *PANELS[panel][2], "sleep", ".12", "click", 1, "sleep", ".14",
            "mousemove", 10, 10)

    def frame():
        assert process.poll() is None, "Runtime exited while checking the object wait"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop(NOTICE)

    def delta(a, b):
        return sum(pixel != (0, 0, 0) for pixel in ImageChops.difference(a, b).getdata())

    def capture(label, predicate):
        end = time.monotonic() + 8
        while time.monotonic() < end:
            found = frame()
            if predicate(found):
                found.save(out / f"{label}.png")
                return found
            time.sleep(.045)
        found.save(out / f"{label}-missing.png")
        raise AssertionError(f"Object wait result not observed: {label}")

    xdo("mousemove", *PANELS["status"][2], "sleep", ".12", "click", 1, "sleep", ".14", "mousemove", 10, 10)
    time.sleep(2)
    empty = frame()

    def notice(label, button):
        started = time.monotonic()
        act(button)
        found = capture(label, lambda current: delta(current, empty) >= 100)
        elapsed = time.monotonic() - started
        capture(label + "-clear", lambda current: delta(current, empty) < 20)
        return found, elapsed

    open_button, close_button = (224, 533), (232, 565)
    idle, idle_seconds = notice("idle-continues-immediately", open_button)
    assert idle_seconds < 1.7, idle_seconds
    act((399, 552), "alarm")  # Pull at AlarmPanel starts a five-second action.
    time.sleep(.45)
    natural, natural_seconds = notice("natural-finish-continues", open_button)
    assert 2.6 <= natural_seconds < 6.9, natural_seconds
    assert delta(idle, natural) == 0, "Finishing should reach the identical authored action"
    act(open_button, "alarm")  # Open at AlarmPanel starts a separate twelve-second action.
    time.sleep(.45)
    deadline, deadline_seconds = notice("deadline-continues", close_button)
    assert 1.8 <= deadline_seconds < 3.8, deadline_seconds
    still_active, _ = notice("target-still-running", (337, 534))
    assert delta(idle, deadline) >= 100 and delta(still_active, deadline) >= 100
    return {"idle_seconds": idle_seconds, "natural_seconds": natural_seconds,
            "deadline_seconds": deadline_seconds, "target_remained_active": True}


def play(browser, output):
    archive = browser / "studio.zip"
    report = json.loads((browser / "browser-wait-room-object.json").read_text())
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    assert sha256((browser / "saved.studio.json").read_bytes()).hexdigest() == report["project_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    for name, digest in report["linked_sha256"].items():
        assert sha256((game / name).read_bytes()).hexdigest() == digest
    native = play_station(game, output / "wait", game / "project.json",
                          service_check_only=True, service_observer=observe)
    assert native["service_check_passed"]
    endings = play_station(game, output / "both-endings", game / "project.json")
    assert endings["passed"] and endings["native_both_endings_same_visible_consequence"]
    assert endings["native_checkpoint_unchanged"]
    (output / "native-wait-room-object.json").write_text(json.dumps({
        **report, "scummvm": native["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
