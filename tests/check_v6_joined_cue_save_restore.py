"""Reopen a real ScummVM save with two continuations from an unchanged Studio ZIP."""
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
from check_v6_named_native_inspection import extract
from replay_station_cue_capture import ROOF, VERBS

ARCHIVE = "b72ea1ba45218e433b7aa8e5050d3f230ad3de405c31791ef6d541985175cd47"
GAME = "a7232291906f03c4ce3a1cafd2dd4180a323761fa3bfb6b26c73fc8e77c7b279"
GREEN = bytes.fromhex("8ab243")


def sha(blob):
    return sha256(blob).hexdigest()


def run(original, out):
    out.mkdir(parents=True, exist_ok=True)
    assert sha(original.read_bytes()) == ARCHIVE
    with ZipFile(original) as proof:
        desktop, mobile = proof.read("1440.zip"), proof.read("430.zip")
        assert desktop == mobile and sha(mobile) == GAME
    archive = out / "unchanged-studio.zip"
    archive.write_bytes(mobile)
    game = extract(archive, out / "game")

    def observe(folder, process):
        def press(name):
            _click(*VERBS[name])
            time.sleep(.15)
            _click(*PANELS["status"][2])

        def frame():
            assert process.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

        def visible():
            return close_rgb(frame().getpixel(ROOF), GREEN, 10)

        def until_green(label, deadline):
            while time.monotonic() < deadline:
                if visible():
                    frame().save(folder / (label + ".png"))
                    return time.monotonic()
                time.sleep(.08)
            raise AssertionError(f"Native game did not show both results: {label}")

        # Walk once before starting the timer so Save is inside the wait,
        # not before the actor has reached the clicked object.
        _click(*PANELS["status"][2])
        time.sleep(4)
        press("Open")
        started = time.monotonic()
        time.sleep(.8)
        arg, = (value for value in process.args if value.startswith("--savepath="))
        saves = Path(arg.split("=", 1)[1])
        before = set(saves.glob("tentacle.s*"))
        subprocess.run(["xdotool", "key", "alt+7"], check=True, timeout=5)
        bound = started + 2.8
        while time.monotonic() < bound and not set(saves.glob("tentacle.s*")) - before:
            time.sleep(.04)
        slot, = set(saves.glob("tentacle.s*")) - before
        saved_at = time.monotonic() - started
        assert saved_at < 2.8 and slot.stat().st_size
        save_bytes = slot.read_bytes()
        (folder / "pending-slot.bin").write_bytes(save_bytes)
        press("LookAt")
        assert not visible(), "The game already had both results during the saved wait"
        time.sleep(max(0, started + 4.65 - time.monotonic()))
        press("LookAt")
        until_green("original-completion", time.monotonic() + 2.2)

        subprocess.run(["xdotool", "key", "ctrl+7"], check=True, timeout=5)
        reload_at = time.monotonic()
        time.sleep(.8)
        press("LookAt")
        assert not visible(), "Load did not restore the pending state"
        frame().save(folder / "loaded-still-pending.png")
        seen_at = None
        deadline = reload_at + 6
        while time.monotonic() < deadline:
            press("LookAt")
            try:
                seen_at = until_green("loaded-completion", min(deadline, time.monotonic() + .3))
                break
            except AssertionError:
                pass
        assert seen_at is not None, "Reloaded pending invocations never produced both original values"
        assert sha(slot.read_bytes()) == sha(save_bytes)
        return {"awaited_values": [7, 24], "save_slot": slot.name,
                "quick_save_sha256": sha(save_bytes), "saved_after_seconds": saved_at,
                "continued_after_load_seconds": seen_at - reload_at,
                "loaded_state_pending_before_completion": True}

    trace = play_station(game, out / "checkpoint", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert trace["service_check_passed"]
    (out / "pending-results-proof.json").write_text(json.dumps({
        "playable_sha256": GAME, **trace["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
