"""Start the target only remotely and prove a duplicate does not restart it."""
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
    launch = time.monotonic()
    click((224, 533))  # Open the StatusPanel, not the AlarmPanel.
    click(PANELS["status"][2])
    park()
    time.sleep(1.25)  # The source action has a one-second prelude.
    during = status("object-started-remotely")
    assert delta(before, during) >= 100, "The same idle branch ran after the remote action"

    # Fire the same source action while the target's eight-second action
    # is live. A restart would still be alive well after the original end.
    assert time.monotonic() - launch < 5.2, "Second start could miss the active target"
    click((224, 533))
    click(PANELS["status"][2])
    park()
    time.sleep(max(0, 9.9 - (time.monotonic() - launch)))
    after = status("original-completion-not-restarted")
    assert delta(before, after) == 0, "A duplicate remote start restarted or delayed the active action"
    return {"idle_running_pixel_delta": delta(before, during), "before_after_delta": delta(before, after),
            "second_start_did_not_restart": True}


def play(browser, output):
    archive = browser / "studio.zip"
    report = json.loads((browser / "browser-start-room-object.json").read_text())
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
    (output / "native-start-room-object.json").write_text(json.dumps({
        **report, "scummvm": native["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
