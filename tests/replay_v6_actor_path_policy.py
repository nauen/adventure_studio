"""Measure the same y destination with and without the real path-mode switch."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import actor_color_component
from adventure_studio.scumm_station_probe import ACTORS, PANELS, _click, run
from check_v6_named_native_inspection import extract
from replay_station_cue_capture import VERBS


def observe(output, process):
    def point(label, x, min_y, max_y):
        consecutive = 0
        deadline = time.monotonic() + 16
        while process.poll() is None and time.monotonic() < deadline:
            image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            count, center = actor_color_component(image, (192, 198, 832, 460), ACTORS["technician"][0], 18)
            if count > 100 and center is not None:
                cx, cy = (center[0] - 192) / 2, (center[1] - 184) / 2
                consecutive = consecutive + 1 if abs(cx - x) <= 8 and min_y <= cy <= max_y else 0
                if consecutive >= 5:
                    image.save(output / f"actor-{label}.png")
                    return [cx, cy]
            else:
                consecutive = 0
            time.sleep(.09)
        raise AssertionError(f"No native actor at {label}: {count}, {center}")

    initial = point("start", 32, 45, 93)
    result = {"initial": initial}
    for verb, label, lo, hi in (("Open", "guided", 45, 76), ("Pull", "free", 10, 43),
                                ("Close", "guided-again", 45, 76)):
        _click(*VERBS[verb])
        _click(*PANELS["status"][2])
        result[label] = point(label, 104, lo, hi)
    assert result["guided"][1] - result["free"][1] > 22
    assert abs(result["guided"][1] - result["guided-again"][1]) < 3
    return result


if __name__ == "__main__":
    browser, output = map(Path, sys.argv[1:])
    output.mkdir(parents=True, exist_ok=True)
    archive = browser / "430.zip"
    assert archive.read_bytes() == (browser / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    observed = run(game, output / "proof", game / "project.json", service_check_only=True,
                   engine_debug=True, service_observer=observe)
    assert observed["service_check_passed"]
    reg = run(game, output / "endings", game / "project.json")
    assert reg["passed"] and reg["native_both_endings_same_visible_consequence"] and reg["native_checkpoint_unchanged"]
    (output / "actor-path-policy.json").write_text(json.dumps({
        **observed["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")
