"""Play the exact browser-authored archive without replacing game resources."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _measure, close_rgb, run as play_station
from gradio_browser_v6_scene_input import ACTED, FROZEN, READY
from replay_station_authored_animation_marker import click
from replay_station_v6_costume_preload import LINKED

AREA = (470, 244, 566, 298)
CURSOR_AREA = (222, 222, 263, 264)
COLOR = {name: tuple(bytes.fromhex(value[1:]))
         for name, value in (("frozen", FROZEN), ("ready", READY), ("acted", ACTED))}
CONTROL, SERVICE = (65, 88, 120), (80, 105, 125)


def observer(skip):
    def observe(output, process):
        panel = PANELS["status"][2]

        def frame():
            assert process.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

        def move(x, y):
            subprocess.run(["xdotool", "mousemove", str(x), str(y)], check=True, timeout=5)

        def command(verb):
            click(verb)
            click(panel)
            move(10, 10)

        def color_count(image, kind):
            return _measure(image, AREA, COLOR[kind])[0]

        def condition(label, predicate, timeout=12):
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                image = frame()
                if predicate(image):
                    image.save(output / (label + ".png"))
                    return image
                time.sleep(.052)
            frame().save(output / (label + "-missing.png"))
            raise AssertionError(f"Station scene did not reach {label}")

        def seen(kind):
            return color_count(condition(kind, lambda image: color_count(image, kind) >= 100), kind)

        def cursor_diff(label):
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

        visible = cursor_diff("before-cursor")
        assert visible >= 4, "Positive control: no visible engine cursor in capture"
        command((399, 552))       # Pull: blocks inputs, leaves the cursor visible.
        frozen = seen("frozen")
        started = time.monotonic()
        frozen_cursor = cursor_diff("blocked-cursor")
        assert frozen_cursor >= 4, "Blocking input also hid the cursor"
        command((232, 565))       # Close: must not dispatch while Pull is running.
        checked = 0
        until = time.monotonic() + 1
        while time.monotonic() < until:
            image = frame()
            assert color_count(image, "acted") < 100 and color_count(image, "frozen") >= 100
            checked += 1
            time.sleep(.052)
        if skip:
            subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
        ready = seen("ready")
        elapsed = time.monotonic() - started
        if skip:
            assert elapsed < 5.5, "Escape did not reach the authored final state before the wait elapsed"
        else:
            assert elapsed >= 5.5, "The scene ended before its authored wait"
        assert color_count(frame(), "acted") < 100, "The blocked click replayed after the scene"

        command((232, 565))       # Same physical click now starts the other action.
        acted = seen("acted")
        hidden = cursor_diff("hidden-cursor")
        assert hidden <= 2, "The separately authored cursor hide had no effect"
        condition("control-after-scene", lambda image: close_rgb(image.getpixel((208, 224)), CONTROL, 8))
        restored = cursor_diff("cursor-after-room-change")
        assert restored >= 4, "The scene left the cursor hidden after changing room"
        click((768, 400))         # A fresh door input must still work in Control.
        condition("door-input-restored", lambda image: close_rgb(image.getpixel((208, 224)), SERVICE, 8))
        return {"escape": skip, "blocked_frames": checked, "frozen": frozen, "ready": ready,
                "accepted_close": acted, "cursor_before": visible, "cursor_during_input_block": frozen_cursor,
                "cursor_hidden": hidden, "cursor_after": restored, "door_input_restored": True}
    return observe


def run(browser, output):
    report = json.loads((browser / "browser-v6-scene-input.json").read_text())
    project, archive = browser / "station-scene-input.studio.json", browser / "adventure.zip"
    assert sha256(project.read_bytes()).hexdigest() == report["project_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest() for name in LINKED} == report["linked_sha256"]
    variants = []
    for skip in (False, True):
        got = play_station(game, output / ("escape" if skip else "normal"), game / "project.json",
                           service_check_only=True, service_observer=observer(skip))
        assert got["service_check_passed"]
        variants.append(got["service_observation"])
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-v6-scene-input.json").write_text(json.dumps({
        **report, "observed": variants, "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
