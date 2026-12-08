"""Measure the same game rule before, during and after a live native object action."""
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

    def click(point):
        xdo("mousemove", *point, "sleep", ".12", "click", 1)

    def park():
        xdo("mousemove", 10, 10)
        time.sleep(.15)

    def frame():
        assert process.poll() is None, "Runtime exited while checking the object action"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop(NOTICE)

    def delta(a, b):
        return sum(pixel != (0, 0, 0) for pixel in ImageChops.difference(a, b).getdata())

    def observe_frame(label, predicate, timeout=6):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            found = frame()
            if predicate(found):
                found.save(out / f"{label}.png")
                return found
            time.sleep(.045)
        found.save(out / f"{label}-missing.png")
        raise AssertionError(f"Object script state not observed: {label}")

    click(PANELS["status"][2])
    park()
    time.sleep(2)
    empty = frame()

    def status(label):
        click((337, 534))  # Look At.
        click(PANELS["status"][2])
        park()
        result = observe_frame(label, lambda current: delta(current, empty) >= 100)
        observe_frame(label + "-clear", lambda current: delta(current, empty) < 20)
        return result

    before = status("object-idle-before")
    click((399, 552))  # Pull starts the AlarmPanel's own ten-second WIO_ROOM action.
    click(PANELS["alarm"][2])
    park()
    started = time.monotonic()
    during = status("object-running")
    assert delta(before, during) >= 100, "The same idle branch ran while the object action was live"
    time.sleep(max(0, 12 - (time.monotonic() - started)))
    after = status("object-idle-after")
    assert delta(before, after) == 0, "Finishing the object action did not restore the idle branch"
    return {"idle_running_pixel_delta": delta(before, during), "before_after_delta": delta(before, after)}


def play(browser, output):
    archive = browser / "studio.zip"
    report = json.loads((browser / "browser-room-object-script.json").read_text())
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    assert sha256((browser / "saved.studio.json").read_bytes()).hexdigest() == report["project_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    for name, digest in report["linked_sha256"].items():
        assert sha256((game / name).read_bytes()).hexdigest() == digest
    native = play_station(game, output / "object-script", game / "project.json",
                          service_check_only=True, service_observer=observe)
    assert native["service_check_passed"]
    endings = play_station(game, output / "both-endings", game / "project.json")
    assert endings["passed"] and endings["native_both_endings_same_visible_consequence"]
    assert endings["native_checkpoint_unchanged"]
    (output / "native-room-object-script.json").write_text(json.dumps({
        **report, "scummvm": native["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
