"""Verify old and new native click regions in the exact Studio download."""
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


SENTENCE = (388, 473, 641, 497)
ROOF = (400, 192)
NEUTRAL, SCAN, NEIGHBOR = (39, 49, 62), (138, 178, 67), (48, 250, 240)


def observe(output, process):
    old_button, new_button = (236, 577), (416, 577)
    old_label, new_label = (212, 570, 278, 585), (392, 570, 458, 585)
    neighbor_area = (298, 525, 376, 545)
    panel = PANELS["status"][2]
    def park():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
    def walk():
        subprocess.run(["xdotool", "key", "w"], check=True, timeout=5)
        park()
        time.sleep(.25)
    def shot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    def delta(a, b, box):
        return sum(ImageChops.difference(a.crop(box), b.crop(box)).convert("L").histogram()[20:])
    def ink(frame, box):
        return sum(count for count, pixel in frame.crop(box).getcolors(2000)
                   if max(abs(a-b) for a,b in zip(pixel, (123, 68, 180))) <= 12)
    def wait(name, condition):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            frame = shot()
            if condition(frame):
                frame.save(output / f"{name}.png")
                return frame
            time.sleep(.05)
        shot().save(output / f"{name}-missing.png")
        raise AssertionError(f"Native witness did not reach {name}")
    def act(point):
        click(point)
        time.sleep(.15)
        click(panel)
        park()
    def command(label, point, expected):
        walk()
        act((410, 534))   # Push on the panel restores the independent color witness.
        wait(label + "-control", lambda frame: close_rgb(frame.getpixel(ROOF), NEUTRAL, 10))
        walk()
        before = shot()
        click(point)
        park()
        if expected is not None:
            wait(label + "-selected", lambda frame: delta(before, frame, SENTENCE) >= 30)
        else:
            time.sleep(.3)
        click(panel)
        park()
        if expected is not None:
            frame = wait(label, lambda frame: close_rgb(frame.getpixel(ROOF), expected, 10))
            return list(frame.getpixel(ROOF))
        limit = time.monotonic() + 1.8
        while time.monotonic() < limit:
            frame = shot()
            rgb = frame.getpixel(ROOF)
            if not close_rgb(rgb, NEUTRAL, 10):
                frame.save(output / f"{label}-unexpected.png")
                raise AssertionError(f"{label}: inactive region changed the control color to {rgb}")
            time.sleep(.04)
        frame.save(output / f"{label}.png")
        return list(frame.getpixel(ROOF))

    def neutral_neighbor(label, reference):
        # The puzzle click highlights Pull or Close independently of the
        # custom action. Compare both HUDs with Walk selected and no hover.
        walk()
        frame = wait(label + "-neutral", lambda frame: delta(reference, frame, neighbor_area) < 30)
        return delta(reference, frame, neighbor_area)

    click(panel)
    walk()
    time.sleep(2)
    initial = wait("initial-action", lambda frame: ink(frame, old_label) >= 75 and ink(frame, new_label) < 35)
    one = command("old-position-before-moving", old_button, SCAN)
    act((399, 552))
    moved = wait("moved-action", lambda frame: ink(frame, old_label) < 30 and ink(frame, new_label) >= 75)
    neighbor_moved = neutral_neighbor("moved-neighbor", initial)
    absent = command("old-position-after-moving", old_button, None)
    two = command("new-position-after-moving", new_button, SCAN)
    neighbor = command("neighbor-after-moving", (337, 534), NEIGHBOR)
    act((232, 565))
    restored = wait("reset-action", lambda frame: ink(frame, old_label) >= 75 and ink(frame, new_label) < 30)
    neighbor_restored = neutral_neighbor("restored-neighbor", initial)
    three = command("old-position-after-reset", old_button, SCAN)
    gone = command("new-position-after-reset", new_button, None)
    neighbor_reset = command("neighbor-after-reset", (337, 534), NEIGHBOR)
    return {"dispatch_visible": [one, two, three], "dispatch_absent": [absent, gone],
            "neighbor": [neighbor, neighbor_reset], "neighbor_pixel_deltas": [neighbor_moved, neighbor_restored],
            "ink": [[ink(frame, box) for box in (old_label, new_label)]
                                           for frame in (initial, moved, restored)]}


def play(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-verb-layout.studio.json"
    report = json.loads((browser / "browser-verb-layout.json").read_text())
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    custom = report.get("custom", False)
    if custom:
        assert report["reopen_width"] == 430
        assert archive.read_bytes() == (browser / "mobile.zip").read_bytes()
    output.mkdir(parents=True, exist_ok=True)
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in report["linked_sha256"]} == report["linked_sha256"]
    observer = observe
    service = play_station(game, output / "verb", game / "project.json",
                           service_check_only=True, service_observer=observer)
    assert service["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    result = {
        **report, "source_only": False, "marks": service["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }
    (output / "native-verb-layout.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
