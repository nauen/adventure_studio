"""Measure both authored graphic verbs in the browser's exact Station 7 export."""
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

OPEN_RECT = (208, 524, 256, 540)
OPEN_EDGE = (209, 533)
USE_RECT = (384, 496, 432, 512)
USE_CENTER = (409, 504)
PUSH_RECT = (384, 524, 465, 542)
SENTENCE = (392, 472, 632, 496)
NOTICE = (407, 282, 634, 321)


def changed(a, b, rect):
    return sum(color != (0, 0, 0) for color in ImageChops.difference(a.crop(rect), b.crop(rect)).getdata())


def observe(out, process):
    def xdo(*args):
        subprocess.run(["xdotool", *map(str, args)], check=True, timeout=5)

    def shot():
        assert process.poll() is None, "ScummVM exited while measuring the UI"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def parked():
        xdo("mousemove", 10, 10)
        time.sleep(.2)

    def click(point):
        xdo("mousemove", *point, "sleep", ".12", "click", 1)

    def sample(label, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            frame = shot()
            if predicate(frame):
                frame.save(out / f"{label}.png")
                return frame
            time.sleep(.045)
        frame.save(out / f"{label}-missing.png")
        raise AssertionError(f"Native graphic action not observed: {label}")

    def command(label, *, keyboard=False, active=True):
        xdo("key", "w")
        parked()
        before = shot()
        if keyboard:
            xdo("key", "o")
        else:
            click(OPEN_EDGE)
        parked()
        if active:
            caption = sample(label + "-caption", lambda frame: changed(before, frame, SENTENCE) >= 20)
        else:
            assert changed(before, shot(), SENTENCE) == 0, f"{label} selected unavailable Open"
            caption = None
        click(PANELS["status"][2])
        parked()
        if active:
            hit = sample(label + "-dispatched", lambda frame: changed(before, frame, NOTICE) >= 100)
            sample(label + "-clear", lambda frame: changed(before, frame, NOTICE) < 20)
            return caption, changed(before, hit, NOTICE)
        end = time.monotonic() + 1.6
        while time.monotonic() < end:
            assert changed(before, shot(), NOTICE) < 40, f"{label} dispatched unavailable Open"
            time.sleep(.05)
        return None, 0

    def change_action(button, panel="status"):
        click(button)
        click(PANELS[panel][2])
        parked()

    click(PANELS["status"][2])
    parked()
    time.sleep(2)
    original = shot()
    original.save(out / "original-two-icons.png")
    opening, mouse = command("open-by-click-at-strip-edge")
    by_key, keyboard = command("open-by-key", keyboard=True)
    assert changed(opening, by_key, SENTENCE) == 0
    xdo("key", "w")
    parked()
    neutral = shot()
    click(USE_CENTER)
    parked()
    use = sample("adjacent-use-by-click", lambda frame: changed(neutral, frame, SENTENCE) >= 20)
    xdo("key", "w")
    parked()
    xdo("key", "u")
    parked()
    use_key = sample("adjacent-use-by-key", lambda frame: changed(neutral, frame, SENTENCE) >= 20)
    assert changed(use, use_key, SENTENCE) == 0
    assert changed(opening, use, SENTENCE) >= 20
    change_action((399, 552))  # Pull at the StatusPanel.
    renamed, rename_hit = command("renamed-open-by-key", keyboard=True)
    assert changed(renamed, opening, SENTENCE) >= 20
    assert changed(original, renamed, OPEN_RECT) == 0
    change_action((337, 534))  # Look at the StatusPanel dims Open.
    dimmed = sample("dimmed-open", lambda frame: changed(original, frame, OPEN_RECT) >= 20)
    command("dimmed-by-click", active=False)
    command("dimmed-by-key", keyboard=True, active=False)
    change_action((232, 565))  # Close at the StatusPanel hides Open.
    hidden = sample("hidden-open", lambda frame: changed(dimmed, frame, OPEN_RECT) >= 20)
    assert changed(original, hidden, OPEN_RECT) > changed(original, dimmed, OPEN_RECT) >= 20
    command("hidden-by-click", active=False)
    command("hidden-by-key", keyboard=True, active=False)
    change_action((399, 552), "alarm")  # Pull at the AlarmPanel restores Open.
    restored = sample("restored-open", lambda frame: changed(original, frame, OPEN_RECT) == 0)
    _, restored_hit = command("restored-by-click")
    for frame in (dimmed, hidden, restored):
        assert changed(original, frame, USE_RECT) == 0, "Editing Open changed the independent Use bitmap"
        assert changed(original, frame, PUSH_RECT) == 0, "The neighboring Push label changed"
    return {"click_open": mouse, "key_open": keyboard, "renamed_open": rename_hit,
            "restored_open": restored_hit, "dim_pixels": changed(original, dimmed, OPEN_RECT),
            "hidden_pixels": changed(original, hidden, OPEN_RECT), "unavailable_dispatches": 0}


def play(browser, output):
    archive = browser / "desktop.zip"
    report = json.loads((browser / "browser-verb-icons.json").read_text())
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    assert sha256((browser / "desktop.studio.json").read_bytes()).hexdigest() == report["project_sha256"]
    assert archive.read_bytes() == (browser / "mobile.zip").read_bytes()
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    for name, digest in report["linked_sha256"].items():
        assert sha256((game / name).read_bytes()).hexdigest() == digest
    native = play_station(game, output / "verbs", game / "project.json",
                          service_check_only=True, service_observer=observe)
    assert native["service_check_passed"]
    endings = play_station(game, output / "both-endings", game / "project.json")
    assert endings["passed"] and endings["native_both_endings_same_visible_consequence"]
    assert endings["native_checkpoint_unchanged"]
    (output / "native-verb-icons.json").write_text(json.dumps({
        **report, "scummvm": native["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
