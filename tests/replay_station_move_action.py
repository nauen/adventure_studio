"""Observe the old and new native keys in the exact Studio download."""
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
from replay_station_authored_animation_marker import click


SENTENCE = (388, 473, 641, 497)
WITNESS = (268, 273, 770, 338)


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
    def command(label, point, active):
        walk()
        start = shot()
        click(point)
        park()
        if active:
            wait(label + "-selected", lambda frame: delta(start, frame, SENTENCE) >= 30)
        else:
            time.sleep(.3)
        before_panel = shot()
        click(panel)
        park()
        if active:
            observed = 0
            def response(frame):
                nonlocal observed
                observed = max(observed, delta(before_panel, frame, WITNESS))
                return observed >= 100
            try:
                seen = wait(label, response)
                wait(label + "-clear", lambda frame: delta(before_panel, frame, WITNESS) < 30)
            except AssertionError:
                before_panel.save(output / (label + "-before-click.png"))
                print(f"{label}: response pixel maximum={observed}; panel={panel}; verb={point}", flush=True)
                raise
            return delta(before_panel, seen, WITNESS)
        limit = time.monotonic() + 1.8
        peak = 0
        while time.monotonic() < limit:
            peak = max(peak, delta(start, shot(), WITNESS))
            time.sleep(.04)
        shot().save(output / f"{label}.png")
        assert peak < 45, f"{label} still dispatched the moved action: {peak}"
        return peak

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
    one = command("old-position-before-moving", old_button, True)
    act((399, 552))
    moved = wait("moved-action", lambda frame: ink(frame, old_label) < 30 and ink(frame, new_label) >= 75)
    neighbor_moved = neutral_neighbor("moved-neighbor", initial)
    absent = command("old-position-after-moving", old_button, False)
    two = command("new-position-after-moving", new_button, True)
    neighbor = command("neighbor-after-moving", (337, 534), True)
    act((232, 565))
    restored = wait("reset-action", lambda frame: ink(frame, old_label) >= 75 and ink(frame, new_label) < 30)
    neighbor_restored = neutral_neighbor("restored-neighbor", initial)
    three = command("old-position-after-reset", old_button, True)
    gone = command("new-position-after-reset", new_button, False)
    return {"dispatch_visible": [one, two, three], "dispatch_absent": [absent, gone],
            "neighbor": neighbor, "neighbor_pixel_deltas": [neighbor_moved, neighbor_restored],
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
    (output / "native-verb-layout.json").write_text(json.dumps({
        **report, "source_only": False, "marks": service["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")



if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
