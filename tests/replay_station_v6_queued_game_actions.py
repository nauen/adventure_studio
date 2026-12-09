"""Observe the actual queue through the authored and exported Station 7 game."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from queued_game_actions_scenario import FAR_MARKER, LINKED
from replay_station_cue_capture import ROOF, VERBS

ACTIVE, READY = (190, 132, 59), (138, 178, 67)
FAR_PIXEL = (192 + 145 * 2, 184 + 30 * 2)
FAR_DOOR = (800, 400)


def observe(output, process):
    def frame():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def press(name, point):
        _click(*VERBS[name])
        time.sleep(.15)
        x, y = point
        subprocess.run(["xdotool", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
                        "mousemove", "10", "10"], check=True, timeout=5)

    def await_color(label, rgb, timeout=12):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            view = frame()
            if close_rgb(view.getpixel(ROOF), rgb, 10):
                view.save(output / (label + ".png"))
                return time.monotonic()
            time.sleep(.05)
        view.save(output / (label + "-missing.png"))
        raise AssertionError(f"Native game-action witness missing: {label}")

    def arm(verb):
        press(verb, PANELS["status"][2])
        return await_color(f"{verb}-cue-armed", ACTIVE)

    def queue_far(armed):
        _click(*VERBS["LookAt"])
        time.sleep(max(.08, armed + .65 - time.monotonic()))
        _click(*FAR_DOOR)

    def marked(view):
        return close_rgb(view.getpixel(FAR_PIXEL), FAR_MARKER, 10)

    ordinary = arm("Close")
    queue_far(ordinary)
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        view = frame()
        if close_rgb(view.getpixel(ROOF), READY, 10):
            view.save(output / "wait-released.png")
            assert marked(view), "Wait was released before the real far-door action"
            waited = time.monotonic() - ordinary
            break
        time.sleep(.025)
    else:
        raise AssertionError("Queue wait never resumed")
    time.sleep(.6)
    cancel = arm("Open")
    queue_far(cancel)
    early = await_color("cancel-released", READY)
    deadline = time.monotonic() + 2.5
    while time.monotonic() < deadline:
        assert not marked(frame()), "The cancelled far-door action still ran"
        time.sleep(.07)
    press("LookAt", FAR_DOOR)
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        view = frame()
        if marked(view):
            view.save(output / "immediate-retry-far-door.png")
            break
        time.sleep(.06)
    else:
        raise AssertionError("A fresh player click did not work after cancelling the old one")
    return {"wait_seconds": waited, "cancel_seconds": early - cancel, "cancelled_click_did_not_execute": True,
            "fresh_click_executed": True}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run(output):
    meta = json.loads((output / "browser-queued-game-actions.json").read_text())
    archive, saved, desktop = (output / n for n in ("adventure.zip", "queue.studio.json", "desktop.zip"))
    assert meta["passed"] and meta["reopen_width"] == 430
    assert digest(archive) == digest(desktop) == meta["archive_sha256"] and digest(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == meta["linked_sha256"]
    detail = play_station(game, output / "queue", game / "project.json",
                          service_check_only=True, service_observer=observe)
    assert detail["service_check_passed"]
    end = play_station(game, output / "both-endings", game / "project.json")
    assert end["passed"] and end["native_both_endings_same_visible_consequence"] and end["native_checkpoint_unchanged"]
    (output / "native-queued-game-actions.json").write_text(json.dumps({
        **meta, **detail["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
