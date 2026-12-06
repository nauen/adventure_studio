"""Observe the cabinet in the exact game exported from the normal Studio."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from replay_station_authored_animation_marker import click

COVER_AREA = (608, 328, 640, 360)
CHILD_AREA = (672, 328, 704, 360)
TALK_AREA = (428, 256, 620, 280)
COVER_C1, COVER_C2, CHILD_COLOR = (240, 175, 95), (160, 230, 55), (225, 80, 180)


def observe(output, process):
    def screenshot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def parked():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def act(verb_xy, obj_xy):
        click(verb_xy)
        click(obj_xy)
        parked()

    def color(frame, area, wanted):
        return sum(close_rgb(pixel, wanted, 8) for pixel in frame.crop(area).getdata())

    def changed(first, second, area):
        return sum(ImageChops.difference(first.crop(area), second.crop(area)).convert("L").histogram()[20:])

    def wait(label, predicate):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            frame = screenshot()
            if predicate(frame):
                frame.save(output / f"{label}.png")
                return frame
            time.sleep(.07)
        frame.save(output / f"{label}-missing.png")
        raise AssertionError(f"Native parent-state probe did not see {label}")

    def look(label, permitted):
        before = screenshot()
        act((335, 534), (688, 344))
        if permitted:
            frame = wait(label, lambda f: changed(before, f, TALK_AREA) >= 100)
            wait(label + "-clear", lambda f: changed(before, f, TALK_AREA) < 20)
            return changed(before, frame, TALK_AREA)
        until = time.monotonic() + 2.3
        peak = 0
        while time.monotonic() < until:
            peak = max(peak, changed(before, screenshot(), TALK_AREA))
            time.sleep(.06)
        screenshot().save(output / f"{label}.png")
        assert peak < 40, "Ineligible child still executes LookAt"
        return peak

    parked()
    initial = wait("cabinet-closed", lambda f: color(f, COVER_AREA, COVER_C1) >= 600)
    assert color(initial, CHILD_AREA, CHILD_COLOR) < 20, "Child drawn through closed parent"
    no_hit_before = look("closed-not-selectable", False)
    act((230, 534), PANELS["status"][2])
    shown = wait("child-shown-after-opening", lambda f: color(f, COVER_AREA, COVER_C2) >= 600
                 and color(f, CHILD_AREA, CHILD_COLOR) >= 600)
    clicked = look("open-selectable", True)
    act((232, 565), PANELS["status"][2])
    wait("child-hidden-after-reset", lambda f: color(f, COVER_AREA, COVER_C1) >= 600
         and color(f, CHILD_AREA, CHILD_COLOR) < 20)
    no_hit_after = look("reset-not-selectable", False)
    return {"pixels_after_opening": color(shown, CHILD_AREA, CHILD_COLOR),
            "hidden_click_pixels_before": no_hit_before, "visible_click_pixels": clicked,
            "hidden_click_pixels_after": no_hit_after}


def play(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-cabinet.studio.json"
    report = json.loads((browser / "browser-object-visibility.json").read_text())
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == report["linked_sha256"]
    service = play_station(game, output / "cabinet", game / "project.json",
                           service_check_only=True, service_observer=observe)
    assert service["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-object-visibility.json").write_text(json.dumps({
        **report, "marks": service["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
