"""Follow the ordinary walk before and after clearing the saved Studio binding."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _walk_click, actor_color_component
from adventure_studio.scumm_station_probe import ACTORS, PANELS, ROOM_COLORS, close_rgb, run as play_station
from replay_station_v6_costume_preload import LINKED
from test_native_actor_behavior_baseline import ROUTE

AREA = (204, 274, 448, 436)
TEXT = ((263, 219, 420, 257), (591, 219, 820, 257))
VERBS = {"Pull": (399, 552), "Close": (232, 565), "Open": (230, 534)}


def observe(output, process, active):
    def frame():
        assert process.poll() is None, "ScummVM stopped during the walking trial"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def wait(label, condition, timeout=12):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            image = frame()
            if condition(image):
                image.save(output / (label + ".png"))
                return image
            time.sleep(.035)
        image.save(output / (label + "-missing.png"))
        raise AssertionError(f"Native walking trial did not reach {label}")

    def use(verb):
        _click(*VERBS[verb])
        time.sleep(.15)
        x, y = PANELS["status"][2]
        subprocess.run(["xdotool", "mousemove", str(x), str(y), "sleep", ".15",
                        "click", "1", "mousemove", "10", "10"], check=True, timeout=5)

    def changes(before, after, box):
        return sum(ImageChops.difference(before.crop(box), after.crop(box)).convert("L").histogram()[20:])

    def caption(label, expected):
        before = frame()
        use("Close")
        observed = wait(label, lambda f: changes(before, f, TEXT[expected]) > 50)
        assert changes(before, observed, TEXT[1 - expected]) < 20
        wait(label + "-cleared", lambda f: all(changes(before, f, box) < 20 for box in TEXT))
        return changes(before, observed, TEXT[expected])

    def center(image):
        return actor_color_component(image, AREA, ACTORS["technician"][0], 18)[1]

    def at(image, x, y):
        spot = center(image)
        return bool(spot and abs((spot[0] - 192) / 2 - x) <= 5
                    and abs(spot[1] - (initial_y + 2 * (y - 85))) <= 8)

    start = center(frame())
    assert start is not None
    initial_y = start[1]
    result = {"before_pixels": caption("before-walk", 0)}

    for lap in range(2):
        use("Pull")
        path = []
        for x, y in ROUTE:
            view = wait(f"lap-{lap}-corner-{x}-{y}", lambda f: at(f, x, y))
            path.append(center(view))
        result[f"lap_{lap}_corners"] = path
        time.sleep(1.3)
        still = frame()
        assert at(still, 32, 85), "Actor missed the original rest position"
        result[f"lap_{lap}_caption_pixels"] = caption(f"lap-{lap}-walk-result", int(active))
        if lap == 0:
            use("Open")
            time.sleep(1)
            result["reset_before_exit_pixels"] = caption("reset-before-exit", 0)
            _walk_click(240, 400)
            wait("left-service", lambda f: close_rgb(f.getpixel((208, 224)), ROOM_COLORS["control"], 8))
            _walk_click(768, 400)
            wait("returned-to-service", lambda f: close_rgb(f.getpixel((208, 224)), ROOM_COLORS["service"], 8)
                 and at(f, 32, 85))
            # The incoming room and actor can already be visible during the
            # transition. Like Station's first entry, allow its verb UI to settle.
            subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
            time.sleep(2)
            result["reset_pixels"] = caption("after-reentry-before-walk", 0)
    return result


def run(output):
    proof = json.loads((output / "browser-walk-report.json").read_text())
    archive = output / "adventure.zip"
    assert proof["passed"] and proof["reopen_width"] == 430
    assert (output / "desktop.zip").read_bytes() == archive.read_bytes()
    checks = {}
    digest = lambda p: sha256(p.read_bytes()).hexdigest()
    for name, stem, archive in (("active", "walk", archive), ("cleared", "cleared", output / "cleared.zip")):
        variant = proof["variants"][name]
        assert digest(output / (stem + ".studio.json")) == variant["saved_sha256"]
        assert digest(archive) == variant["archive_sha256"]
        game = output / ("game-" + name)
        game.mkdir()
        with ZipFile(archive) as linked:
            for file in (*LINKED, "game-goal.json", "story.json"):
                (game / file).write_bytes(linked.read(file))
        assert {file: digest(game / file) for file in LINKED} == variant["linked_sha256"]
        result = play_station(game, output / ("walk-" + name), game / "project.json", service_check_only=True,
                              service_observer=lambda directory, process: observe(directory, process, name == "active"))
        assert result["service_check_passed"]
        checks[name] = result["service_observation"]
    game = output / "game-active"
    endings = play_station(game, output / "both-endings", game / "project.json")
    assert endings["passed"] and endings["native_checkpoint_unchanged"]
    assert endings["normal_native_ending_exit_code"] == endings["loaded_native_ending_exit_code"] == 0
    (output / "native-walk-report.json").write_text(json.dumps({
        **proof, "observed": checks, "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
