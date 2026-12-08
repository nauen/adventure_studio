"""Prove the captured value in the exact browser-authored Station 7 export."""
from hashlib import sha256
import json
import os
from pathlib import Path
from subprocess import run
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station

VERBS = {"Pull": (420, 562), "Open": (230, 534), "Close": (232, 565), "LookAt": (337, 534)}
FINISH_TEXT = {"seven": (428, 236, 668, 269), "forty-one": (428, 287, 668, 320)}
ROOF = (400, 192)


def witness(path, process, parallel=False):
    def frame():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def press(name):
        _click(*VERBS[name])
        time.sleep(.15)
        _click(*PANELS["status"][2])
        run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def until(label, pred, timeout=8):
        limit = time.monotonic() + timeout
        while time.monotonic() < limit:
            seen = frame()
            value = pred(seen)
            if value:
                seen.save(path / f"{label}.png")
                return value
            time.sleep(.045)
        frame().save(path / f"{label}-missing.png")
        raise AssertionError(f"Native event not observed: {label}")

    baseline = frame()
    assert close_rgb(baseline.getpixel(ROOF), (39, 49, 62), 10), baseline.getpixel(ROOF)
    press("Pull")
    pull_at = until("pull-seven-start", lambda f: time.monotonic() if close_rgb(f.getpixel(ROOF), (138, 178, 67), 10) else None)
    if parallel:
        time.sleep(max(0, pull_at + 2.15 - time.monotonic()))
    press("Open")
    open_at = until("open-global-changed", lambda f: time.monotonic() if close_rgb(f.getpixel(ROOF), (190, 132, 59), 10) else None)
    assert 0 < open_at - pull_at < 3, (pull_at, open_at)
    # Native stored-value messages have no effect before the delayed cue has finished.
    time.sleep(max(0, pull_at + 4.35 - time.monotonic()))

    def text_seen(label, expected):
        before = frame()
        press("Close")
        def predicate(current):
            scores = {key: sum(ImageChops.difference(before.crop(box), current.crop(box))
                               .convert("L").histogram()[20:]) for key, box in FINISH_TEXT.items()}
            other = next(key for key in FINISH_TEXT if key != expected)
            if scores[other] >= 100 and scores[expected] < 70:
                current.save(path / f"{label}-unexpected-{other}.png")
                raise AssertionError(f"Expected {expected}, displayed {other}: {scores}")
            return scores if scores[expected] >= 100 and scores[other] < 70 else None
        return until(label, predicate), before

    first, idle_text = text_seen("first-result", "seven")
    # Check clearing against the same palette, not the room before the source changed.
    until("first-notice-cleared", lambda f: max(sum(ImageChops.difference(
        idle_text.crop(box), f.crop(box)).convert("L").histogram()[20:]) for box in FINISH_TEXT.values()) < 50)
    if parallel:
        time.sleep(max(0, open_at + 4.35 - time.monotonic()))
    else:
        press("Open")
        time.sleep(4.5)
    second, idle_text = text_seen("second-result", "forty-one")
    result = {"source_switch_s": open_at - pull_at, "first": first, "second": second}
    if parallel:
        until("second-notice-cleared", lambda f: max(sum(ImageChops.difference(
            idle_text.crop(box), f.crop(box)).convert("L").histogram()[20:]) for box in FINISH_TEXT.values()) < 50)
        # Both new starts carry seven. After the one stop, neither slot
        # may change the observed result from forty-one to seven.
        press("Pull")
        pending = until("new-seven-attempt", lambda f: time.monotonic() if close_rgb(
            f.getpixel(ROOF), (138, 178, 67), 10) else None)
        time.sleep(.65)
        press("Pull")
        press("LookAt")
        stopped = until("cancel-acknowledged", lambda f: time.monotonic() if close_rgb(
            f.getpixel(ROOF), (240,210,61), 8) else None)
        assert stopped - pending < 3.2
        time.sleep(4.45)
        result["after_cancelling_both"], _ = text_seen("both-cancelled", "forty-one")
        result["second_completed_without_third_trigger"] = True
    return result


def verify(browser, output, parallel=False):
    output.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((browser / "browser-cue-capture.json").read_text())
    project = browser / "station-cue-capture.studio.json"
    archive = browser / "adventure.zip"
    assert metadata["passed"] and metadata["mobile_fresh_reopen"]
    assert sha256(project.read_bytes()).hexdigest() == metadata["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == metadata["archive_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    for name in ("tentacle.000", "tentacle.001"):
        assert sha256((game / name).read_bytes()).hexdigest() == metadata["linked_sha256"][name]
    detail = play_station(game, output / "value-proof", game / "project.json",
                          service_check_only=True,
                          service_observer=lambda folder, proc: witness(folder, proc, parallel))
    assert detail["service_check_passed"]
    end = play_station(game, output / "both-endings", game / "project.json")
    assert end["passed"] and end["native_both_endings_same_visible_consequence"]
    assert end["native_checkpoint_unchanged"]
    (output / "native-cue-capture.json").write_text(json.dumps({
        **metadata, "first_captured_value": 7, "second_captured_value": 41,
        "proof": detail["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:3]), "--parallel" in sys.argv[3:])
