"""Measure controls in stock ScummVM using the byte-identical Studio export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _measure, run as play_station
from gradio_browser_v6_gameplay_controls import RELEASE_DELAY
from replay_station_authored_animation_marker import click
from replay_station_v6_costume_preload import LINKED
from replay_station_v6_scene_input import AREA, COLOR, CURSOR_AREA

PULL, OPEN, CLOSE = (399, 552), (230, 534), (232, 565)


def observe(output, process):
    def frame():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def move(x, y):
        subprocess.run(["xdotool", "mousemove", str(x), str(y)], check=True, timeout=5)

    def act(verb, panel="status"):
        click(verb)
        click(PANELS[panel][2])
        move(10, 10)

    def key_at_panel(key):
        subprocess.run(["xdotool", "key", key], check=True, timeout=5)
        click(PANELS["status"][2])
        move(10, 10)

    def count(image, kind):
        return _measure(image, AREA, COLOR[kind])[0]

    def wait_color(label, kind, timeout=5):
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            image = frame()
            if count(image, kind) >= 100:
                image.save(output / (label + ".png"))
                return time.monotonic()
            time.sleep(.08)
        frame().save(output / (label + "-missing.png"))
        raise AssertionError(f"Station did not reach {label}: {kind}")

    def cursor_pixels(label):
        move(240, 240)
        time.sleep(.13)
        near = frame()
        move(688, 228)
        time.sleep(.13)
        far = frame()
        near.save(output / (label + "-near.png"))
        far.save(output / (label + "-far.png"))
        patch = ImageChops.difference(near.crop(CURSOR_AREA), far.crop(CURSOR_AREA))
        return sum(pixel != (0, 0, 0) for pixel in patch.getdata())

    assert cursor_pixels("initial") >= 4
    act(PULL)
    locked_at = wait_color("locked", "frozen")
    visible = cursor_pixels("locked")
    assert visible >= 4, "Input hold also hid the cursor"
    act(CLOSE)
    key_at_panel("o")
    until = time.monotonic() + 1
    while time.monotonic() < until:
        image = frame()
        assert count(image, "acted") < 100 and count(image, "frozen") >= 100
        time.sleep(.07)
    time.sleep(max(0, locked_at + RELEASE_DELAY + .6 - time.monotonic()))
    assert count(frame(), "acted") < 100, "A click queued during the hold replayed"
    act(CLOSE)
    wait_color("accepted-after-one-release", "acted")

    act(PULL, "alarm")
    hidden_at = wait_color("hidden", "ready")
    hidden = cursor_pixels("hidden")
    assert hidden <= 2, "Author hid neither the game cursor nor its near-position pixels"
    act(CLOSE)
    assert wait_color("click-without-pointer", "acted") - hidden_at < RELEASE_DELAY
    time.sleep(max(0, hidden_at + RELEASE_DELAY + .6 - time.monotonic()))
    restored = cursor_pixels("restored")
    assert restored >= 4, "Scheduled pointer restoration did not fire"

    act(OPEN)
    scene_at = wait_color("overlap", "ready")
    time.sleep(max(0, scene_at + RELEASE_DELAY + .6 - time.monotonic()))
    act(CLOSE)
    image = frame()
    assert count(image, "ready") >= 100 and count(image, "acted") < 100, "Unlock escaped the temporary scene's hold"
    time.sleep(max(0, scene_at + 10.6 - time.monotonic()))
    act(CLOSE)
    wait_color("accepted-after-scene", "acted")
    return {"duplicate_lock_released_once": True, "presses_blocked_without_hiding_pointer": True,
            "click_with_hidden_pointer": True, "outer_scene_kept_its_hold": True,
            "cursor_pixels_locked": visible, "cursor_pixels_hidden": hidden, "cursor_pixels_restored": restored}


def run(output):
    browser = json.loads((output / "browser-controls-report.json").read_text())
    digest = lambda path: sha256(path.read_bytes()).hexdigest()
    archive, saved = output / "adventure.zip", output / "controls.studio.json"
    assert browser["passed"] and browser["reopen_width"] == 430
    assert digest(archive) == browser["archive_sha256"] and digest(saved) == browser["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    hashes = {name: digest(game / name) for name in LINKED}
    assert hashes == browser["linked_sha256"]
    replay = play_station(game, output / "controls", game / "project.json",
                          service_check_only=True, service_observer=observe)
    assert replay["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    assert hashes == {name: digest(game / name) for name in LINKED}
    (output / "native-controls-report.json").write_text(json.dumps({
        **browser, "observed": replay["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True, "same_desktop_mobile_export": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
