"""Observe the opposite outcomes of the same native status-panel interaction."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_station_probe import (
    PANELS, close_rgb, in_room, observation, panel_active, run as play_station,
)
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from replay_station_authored_room_cue import signal_audio
from station_parallel_signal_fixture import COMPLETION_RGB
from test_station_room_cue_condition_fixture import condition_at_status


def observe(output, process):
    audio = output / "station-alarm.raw"
    samples = []
    phases = {}
    began = time.monotonic()

    def sample():
        if process.poll() is not None:
            raise RuntimeError("ScummVM exited during the condition test")
        label = f"cue-condition-{len(samples):03d}"
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        image.save(output / f"scummvm-{label}.png", compress_level=1)
        frame = observation(output, label)
        if not in_room(frame, "service"):
            raise ValueError("The condition test left the Service room")
        current = {"seconds": time.monotonic() - began,
                   "alarm": panel_active(frame, "alarm"), "status": panel_active(frame, "status"),
                   "status_cover": frame["panel_covers"]["status"],
                   "power_660_hz": signal_audio(audio),
                   "complete": close_rgb(image.getpixel((400, 192)), COMPLETION_RGB, 12)}
        samples.append(current)
        return current

    def wait(key, predicate, duration):
        deadline = time.monotonic() + duration
        while time.monotonic() < deadline:
            current = sample()
            if predicate(current):
                phases[key] = current
                return
            time.sleep(.055)
        raise AssertionError(f"Missing visible condition phase: {key}")

    def activate(verb_x, verb_y, panel):
        _click(verb_x, verb_y)
        time.sleep(.15)
        _click(*PANELS[panel][2])

    baseline = sample()
    phases["baseline"] = baseline
    threshold = max(35, baseline["power_660_hz"] * 3)
    try:
        if baseline["alarm"] or baseline["status"] or baseline["complete"]:
            raise ValueError("Expected idle Station 7 panels before testing")
        activate(392, 524, "alarm")  # Ordinary Push starts the authored cue.
        wait("active", lambda f: f["alarm"] and f["power_660_hz"] >= threshold and not f["status"], 8)
        activate(399, 552, "status")  # Ordinary Pull evaluates running.
        wait("running_branch", lambda f: f["status"] and f["alarm"] and not f["complete"]
             and f["power_660_hz"] >= threshold, 2.5)
        wait("finished_still_lit_status", lambda f: f["complete"] and f["status"] and not f["alarm"]
             and f["power_660_hz"] < threshold, 5)
        # The player sprite can partly mask the panel after the interaction.
        # Require positive cover pixels relative to the measured idle panel.
        activate(399, 552, "status")  # Same object+verb, now evaluates stopped.
        wait("stopped_branch", lambda f: f["complete"] and not f["status"] and f["status_cover"] >= max(256, baseline["status_cover"] // 2)
             and not f["alarm"] and f["power_660_hz"] < threshold, 4)
        return phases
    finally:
        (output / "cue-condition-observations.json").write_text(json.dumps(
            {"phases": phases, "samples": samples}, indent=2) + "\n")


def run(output, compiler, existing_project):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(existing_project.read_text())
    archive = export_native_project(condition_at_status(raw), compiler, output / "station-condition.zip",
                                    story_raw=story)
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    replay_linked(game, output, archive)


def replay_linked(game, output, archive):
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            if (game / name).read_bytes() != linked.read(name):
                raise ValueError(f"{name} differs from the original linked archive")
    result = play_station(game, output / "run", game / "project.json",
                          service_check_only=True, service_observer=observe)
    if not result["service_check_passed"]:
        raise ValueError("The independent Service observer was not completed")
    (output / "native-room-cue-condition.json").write_text(json.dumps(
        {"passed": True, "zip_sha256": sha256(archive.read_bytes()).hexdigest(),
         "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest()
                           for name in ("tentacle.000", "tentacle.001")}}, indent=2) + "\n")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[0] == "--linked":
        replay_linked(*(Path(arg) for arg in args[1:]))
    else:
        run(*(Path(arg) for arg in args))
