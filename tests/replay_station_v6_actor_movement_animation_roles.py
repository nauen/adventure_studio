"""Measure a distinct walk frame and a looping stand at a fixed world point."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import EVACUATION_CLICK, _click, evacuation_observation, run as play_station
from station_actor_stride_evidence import measure_pilot_pose


def observe(output, process):
    def frame():
        assert process.poll() is None
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        observed = evacuation_observation(image)
        assert observed["camera"] == 160 and observed["panel_ready"] < 10, observed
        return image, observed

    def choose_and_click(verb):
        _click(*verb)
        time.sleep(.25)
        _click(*EVACUATION_CLICK)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def capture_until(label, predicate):
        stop = time.monotonic() + 10
        while time.monotonic() < stop:
            image, observation = frame()
            if predicate(image, observation):
                image.save(output / f"{label}.png")
                return observation
            time.sleep(.025)
        image.save(output / f"{label}-failure.png")
        raise AssertionError(f"{label}: {observation}")

    def at(view, x):
        return view["pilot_x"] is not None and abs(view["pilot_x"] - x) <= 6

    _, baseline = frame()
    assert at(baseline, 104) and baseline["signal_pixels"] < 10, baseline
    choose_and_click((399, 552))  # Pull: change both roles and walk.
    walk = capture_until("authored-walk-frame", lambda _, v:
                         v["pilot_x"] is not None and 120 <= v["pilot_x"] <= 201 and v["signal_pixels"] > 20)
    idle = {}
    for pose in ("Pose0", "Stride"):
        idle[pose] = capture_until("authored-stand-" + pose, lambda image, v:
                                  at(v, 216) and v["signal_pixels"] < 10 and measure_pilot_pose(image) == pose)
    choose_and_click((232, 535))  # Open: restore default walk/stand before reference endings.
    returned = capture_until("original-pose-restored", lambda image, v:
                             at(v, 104) and v["signal_pixels"] < 10 and measure_pilot_pose(image) == "Pose0")
    return {"before": baseline, "walking_with_signal_pose": walk, "standing_at_fixed_position": idle,
            "restored_original_pose": returned}


def play(browser, output):
    report = json.loads((browser / "browser-actor-movement-animation-roles.json").read_text())
    archive = browser / "studio.zip"
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    assert sha256((browser / "saved.studio.json").read_bytes()).hexdigest() == report["project_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    for name, digest in report["linked_sha256"].items():
        assert sha256((game / name).read_bytes()).hexdigest() == digest
    native = play_station(game, output / "gameplay", game / "project.json", airlock_pacing_observer=observe)
    assert native["passed"] and native["native_checkpoint_unchanged"]
    assert native["normal_native_ending_exit_code"] == native["loaded_native_ending_exit_code"] == 0
    (output / "native-actor-movement-animation-roles.json").write_text(json.dumps({
        **report, "scummvm": native["airlock_pacing_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(Path(sys.argv[1]), Path(sys.argv[2]))
