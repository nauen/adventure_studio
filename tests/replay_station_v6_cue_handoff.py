"""Play the exact normal-editor handoff and original Station 7 endings."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from gradio_browser_v6_cue_handoff import LINKED
from replay_station_cue_capture import FINISH_TEXT, ROOF, VERBS


def witness(output, proc):
    def frame():
        assert proc.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def press(name):
        _click(*VERBS[name])
        time.sleep(.15)
        _click(*PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def await_frame(name, predicate, timeout=12):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            current = frame()
            if predicate(current):
                current.save(output / (name + ".png"))
                return time.monotonic()
            time.sleep(.055)
        frame().save(output / (name + "-missing.png"))
        raise AssertionError(f"Native handoff witness not observed: {name}")

    def result(label):
        before = frame()
        press("Close")

        def hits(image, key):
            return sum(ImageChops.difference(before.crop(FINISH_TEXT[key]), image.crop(FINISH_TEXT[key]))
                       .convert("L").histogram()[20:])

        await_frame(label, lambda image: hits(image, "forty-one") >= 100 and hits(image, "seven") < 70)
        await_frame(label + "-gone", lambda image: all(hits(image, key) < 50 for key in FINISH_TEXT))

    press("Pull")
    started = await_frame("source-reads-seven", lambda f: close_rgb(f.getpixel(ROOF), (138, 178, 67), 10))
    press("Open")
    changed = await_frame("global-changed-to-forty-one", lambda f: close_rgb(f.getpixel(ROOF), (190, 132, 59), 10))
    assert 0 < changed - started < 3
    time.sleep(max(0, started + 4.45 - time.monotonic()))
    result("target-captured-at-handoff")
    press("Pull")
    cancelled = await_frame("second-source-starts", lambda f: close_rgb(f.getpixel(ROOF), (138, 178, 67), 10))
    press("LookAt")
    assert time.monotonic() - cancelled < 3
    time.sleep(4.5)
    result("after-cancellation-still-forty-one")
    return {"target_received": 41, "cancelled_source_did_not_transfer": True}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run(output):
    meta = json.loads((output / "browser-cue-handoff.json").read_text())
    archive, saved, desktop = (output / n for n in ("adventure.zip", "handoff.studio.json", "desktop.zip"))
    assert meta["passed"] and meta["reopen_width"] == 430
    assert digest(archive) == digest(desktop) == meta["archive_sha256"] and digest(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == meta["linked_sha256"]
    detail = play_station(game, output / "handoff", game / "project.json",
                          service_check_only=True, service_observer=witness)
    assert detail["service_check_passed"]
    end = play_station(game, output / "both-endings", game / "project.json")
    assert end["passed"] and end["native_both_endings_same_visible_consequence"] and end["native_checkpoint_unchanged"]
    (output / "native-cue-handoff.json").write_text(json.dumps({
        **meta, **detail["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
